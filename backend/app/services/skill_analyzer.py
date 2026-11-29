"""Evidence-Based Skill Gap Analyzer AI service."""

import json
import logging
from typing import Dict, List, Optional, Tuple

from app.prompts import templates
from app.schemas.models import (
    CareerRole,
    EvidenceSourceBreakdown,
    PriorityLevel,
    SkillClassification,
    SkillGapExplanationAI,
    SkillGapItem,
    SkillGapReport,
    SkillRecord,
)
from app.services.career_matcher import calculate_role_readiness
from app.services.gemini_service import gemini_service
from app.utils.skills_normalizer import normalize_skill_name

logger = logging.getLogger("skilllens.skill_analyzer")


def compute_evidence_confidence(rec: Optional[SkillRecord]) -> Tuple[Optional[int], EvidenceSourceBreakdown]:
    """
    Required formula when all 3 evidence types are available:
      Skill Confidence = (0.50 * Assessment Score) + (0.30 * Practical Project Score) + (0.20 * Verified Evidence Score)
    When an evidence type is unavailable:
      Do NOT assign 0; calculate using available weights normalized, disclose coverage,
      and mark unavailable sources separately.
    """
    if rec is None:
        return None, EvidenceSourceBreakdown(
            available_sources=[],
            unavailable_sources=["Assessment Score", "Practical Project Score", "Verified Evidence Score"],
            coverage_label="0/3 evidence sources (Not Assessed)",
        )

    assessment_score = rec.assessment_score
    project_score = rec.project_evidence_score
    # Derive verified resume/GitHub evidence score if present
    verified_ev = rec.verified_evidence_score
    if verified_ev is None and any(src in rec.evidence_sources for src in ("Resume evidence", "Project evidence")):
        verified_ev = 70.0 if "Project evidence" in rec.evidence_sources else 55.0

    weights_and_vals: List[Tuple[str, float, Optional[float]]] = [
        ("Assessment Score", 0.50, assessment_score),
        ("Practical Project Score", 0.30, project_score),
        ("Verified Evidence Score", 0.20, verified_ev),
    ]
    available = [(name, w, v) for name, w, v in weights_and_vals if v is not None]
    unavailable = [name for name, _, v in weights_and_vals if v is None]

    if not available:
        return None, EvidenceSourceBreakdown(
            available_sources=[],
            unavailable_sources=unavailable,
            coverage_label="0/3 evidence sources (Self-reported only)",
        )

    weight_sum = sum(w for _, w, _ in available)
    confidence = sum((w / weight_sum) * float(v) for _, w, v in available)
    breakdown = EvidenceSourceBreakdown(
        assessment_score=round(assessment_score, 1) if assessment_score is not None else None,
        practical_project_score=round(project_score, 1) if project_score is not None else None,
        verified_evidence_score=round(verified_ev, 1) if verified_ev is not None else None,
        available_sources=[name for name, _, _ in available],
        unavailable_sources=unavailable,
        coverage_label=f"{len(available)}/3 evidence sources",
    )
    return int(round(max(1.0, min(100.0, confidence)))), breakdown


def classify_skill(rec: Optional[SkillRecord], required_proficiency: float) -> SkillClassification:
    """
    Classify into Strong, Developing, Beginner, or Not Assessed.
    Never classify an unassessed skill as a confirmed weakness.
    """
    if rec is None or (rec.assessment_score is None and rec.project_evidence_score is None and rec.verification_status == "unverified"):
        return "Not Assessed"

    demo_prof = rec.demonstrated_proficiency if rec.demonstrated_proficiency is not None else rec.proficiency
    if rec.assessment_score is not None:
        if rec.assessment_score >= 75 and demo_prof >= max(3.0, required_proficiency - 0.8):
            return "Strong"
        if rec.assessment_score >= 45 or demo_prof >= 2.2:
            return "Developing"
        return "Beginner"

    # Project/Resume supported but not yet assessment-tested
    if demo_prof >= max(3.2, required_proficiency - 0.6) and rec.verification_status == "project_supported":
        return "Strong"
    if demo_prof >= 2.0:
        return "Developing"
    return "Beginner"


async def analyze_skill_gaps(
    user_id: str,
    skills: List[SkillRecord],
    role: CareerRole,
    include_ai_explanation: bool = True,
) -> SkillGapReport:
    smap: Dict[str, SkillRecord] = {
        normalize_skill_name(s.name).lower(): s for s in skills
    }
    items: List[SkillGapItem] = []
    missing_skills: List[str] = []
    unassessed_skills: List[str] = []
    strengths: List[str] = []
    priorities: List[str] = []

    all_reqs = list(role.required_skills) + list(role.preferred_skills)
    for req in all_reqs:
        key = normalize_skill_name(req.name).lower()
        rec = smap.get(key)
        claimed = rec.claimed_proficiency if rec else None
        if claimed is None and rec and "Self-reported" in rec.evidence_sources:
            claimed = rec.proficiency
        demonstrated = rec.demonstrated_proficiency if rec else None
        if demonstrated is None and rec and rec.verification_status in ("assessment_verified", "project_supported"):
            demonstrated = rec.proficiency

        curr = rec.proficiency if rec else 0.0
        gap = round(max(0.0, req.required_proficiency - curr), 1)
        status = rec.verification_status if rec else "unverified"
        confidence_score, breakdown = compute_evidence_confidence(rec)
        classification = classify_skill(rec, req.required_proficiency)

        if classification == "Not Assessed":
            unassessed_skills.append(req.name)
        if curr == 0:
            missing_skills.append(req.name)
        if classification == "Strong":
            strengths.append(f"{req.name} ({curr}/5 · {breakdown.coverage_label})")

        if classification == "Not Assessed" and req.importance == "critical":
            priority: PriorityLevel = "High"
        elif gap >= 2.0 and req.importance == "critical":
            priority = "Critical"
        elif gap >= 1.5 or (gap > 0.5 and req.importance == "critical"):
            priority = "High"
        elif gap > 0:
            priority = "Medium"
        else:
            priority = "Low"

        if classification == "Not Assessed":
            rec_imp = f"Not yet assessed: take a diagnostic quiz on {req.name} to establish a verified baseline."
        elif gap > 0:
            rec_imp = f"Bridge {req.name} from {curr}/5 to {req.required_proficiency}/5 via targeted practice and a mini project."
        else:
            rec_imp = f"Meets target proficiency ({curr}/5); maintain depth through applied portfolio work."

        role_resources = [
            f"{lr.title} ({lr.provider})"
            for lr in role.learning_resources
            if normalize_skill_name(lr.skill).lower() == key
        ][:3]
        items.append(
            SkillGapItem(
                skill=req.name,
                claimed_proficiency=claimed,
                demonstrated_proficiency=demonstrated,
                current_proficiency=curr,
                required_proficiency=req.required_proficiency,
                gap=gap,
                importance=req.importance,
                evidence_source=list(rec.evidence_sources) if rec else [],
                evidence_breakdown=breakdown,
                confidence_score=confidence_score,
                classification=classification,
                verification_status=status,
                priority=priority,
                recommended_improvement=rec_imp,
                recommended_resources=role_resources or [f"Search: {req.name} tutorial & docs ({role.role_name})"],
                why_it_matters=req.why_it_matters,
            )
        )

    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    items.sort(key=lambda i: (order[i.priority], -i.gap))

    for item in items:
        if item.gap > 0 and item.priority in ("Critical", "High", "Medium"):
            tag = "Verify" if item.classification == "Not Assessed" else item.priority
            priorities.append(
                f"[{tag}] {item.skill}: current {item.current_proficiency}/5 vs target {item.required_proficiency}/5"
            )

    readiness = calculate_role_readiness(skills, role)
    assessed_count = sum(1 for i in items if i.classification != "Not Assessed")
    unassessed_count = sum(1 for i in items if i.classification == "Not Assessed")

    def _fallback_explanation() -> SkillGapExplanationAI:
        top_gaps = [i for i in items if i.gap > 0][:3]
        return SkillGapExplanationAI(
            executive_summary=(
                f"For {role.role_name}, {assessed_count} of {len(items)} required/preferred skills have assessment or project evidence "
                f"and {unassessed_count} remain Not Assessed. Current verified readiness is {readiness}%."
            ),
            strengths_summary=strengths[:3] or [
                "Complete your first diagnostic assessment to convert claimed skills into verified strengths."
            ],
            top_priorities_rationale=[
                f"{g.skill} ({g.classification}, {g.priority} priority): {g.recommended_improvement}"
                for g in top_gaps
            ] or [f"Core skills for {role.role_name} are well covered."],
        )

    ai_mode = "demo_fallback"
    ai_note: Optional[str] = None
    if not include_ai_explanation:
        explanation = _fallback_explanation()
    elif not gemini_service.is_configured():
        explanation = _fallback_explanation()
        ai_note = "GEMINI_API_KEY not configured: using deterministic evidence gap explanation."
    else:
        try:
            payload = [
                {
                    "skill": i.skill,
                    "classification": i.classification,
                    "claimed_proficiency": i.claimed_proficiency,
                    "demonstrated_proficiency": i.demonstrated_proficiency,
                    "required_proficiency": i.required_proficiency,
                    "confidence_score": i.confidence_score,
                    "coverage": i.evidence_breakdown.coverage_label,
                    "priority": i.priority,
                }
                for i in items
            ]
            prompt = templates.skill_gap_analysis_prompt(
                role.role_name, readiness, json.dumps(payload, indent=2)
            )
            explanation = await gemini_service.generate_structured(
                prompt, SkillGapExplanationAI, timeout_sec=20.0
            )
            ai_mode = "gemini"
        except Exception as exc:
            logger.warning("Skill gap Gemini fallback (%s)", exc)
            explanation = _fallback_explanation()
            ai_note = f"Gemini unavailable ({type(exc).__name__}); using deterministic gap explanation."

    return SkillGapReport(
        user_id=user_id,
        role_id=role.role_id,
        role_name=role.role_name,
        readiness_score=readiness,
        assessed_skills_count=assessed_count,
        unassessed_skills_count=unassessed_count,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        items=items,
        missing_skills=missing_skills,
        unassessed_skills=unassessed_skills,
        strengths=strengths,
        recommended_priorities=priorities[:5],
        explanation=explanation,
    )
