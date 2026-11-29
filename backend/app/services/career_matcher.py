"""AI Career Matcher implementing the required weighted compatibility formula."""

import logging
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel

from app.prompts import templates
from app.schemas.models import (
    CareerMatchBreakdown,
    CareerRecommendationItem,
    CareerRole,
    SkillRecord,
    StudentProfile,
)
from app.services.gemini_service import gemini_service
from app.services.profile_analyzer import anonymize_profile_context
from app.utils.skills_normalizer import normalize_skill_name

logger = logging.getLogger("skilllens.career_matcher")

EVIDENCE_WEIGHTS = {
    "assessment_verified": 1.00,
    "project_supported": 0.90,
    "resume_claimed": 0.78,
    "unverified": 0.65,
}


class CareerExplanationItemAI(BaseModel):
    role_id: str
    why_recommended: List[str]
    next_recommended_action: str


class CareerExplanationsSetAI(BaseModel):
    explanations: List[CareerExplanationItemAI]


def _skill_map(skills: List[SkillRecord]) -> Dict[str, SkillRecord]:
    return {normalize_skill_name(s.name).lower(): s for s in skills}


def calculate_role_readiness(skills: List[SkillRecord], role: CareerRole) -> float:
    """Weighted verified readiness (0..100) across required (85%) and preferred (15%) skills."""
    smap = _skill_map(skills)

    def _score_group(reqs, share: float) -> float:
        if not reqs:
            return 0.0
        total_w = sum(r.weight for r in reqs) or 1.0
        accum = 0.0
        for req in reqs:
            rec = smap.get(normalize_skill_name(req.name).lower())
            if rec is None:
                continue
            mult = EVIDENCE_WEIGHTS.get(rec.verification_status, 0.65)
            ratio = min(1.0, rec.proficiency / max(1.0, req.required_proficiency))
            accum += (req.weight / total_w) * ratio * mult
        return accum * share

    req_share = 0.85 if role.preferred_skills else 1.0
    pref_share = 0.15 if role.preferred_skills else 0.0
    raw = _score_group(role.required_skills, req_share) + _score_group(role.preferred_skills, pref_share)
    return round(max(0.0, min(100.0, raw * 100.0)), 1)


def compute_career_match(
    profile: StudentProfile, skills: List[SkillRecord], role: CareerRole
) -> Tuple[float, CareerMatchBreakdown, List[str], List[str], List[str]]:
    """
    Compute exact Master Prompt matching formula:
    Match Score = (0.35 * Skill Alignment) + (0.25 * Interest Alignment)
                + (0.20 * Education/Experience Alignment) + (0.20 * Preference Alignment)
    All sub-scores normalized to 0..100.
    """
    smap = _skill_map(skills)
    existing_strengths: List[str] = []
    missing_skills: List[str] = []
    required_names = [r.name for r in role.required_skills]

    # 1. Skill Alignment (0..100)
    total_w = sum(r.weight for r in role.required_skills) or 1.0
    skill_accum = 0.0
    for req in role.required_skills:
        rec = smap.get(normalize_skill_name(req.name).lower())
        if rec and rec.proficiency > 0:
            ratio = min(1.0, rec.proficiency / max(1.0, req.required_proficiency))
            skill_accum += (req.weight / total_w) * ratio
            if rec.proficiency >= req.required_proficiency * 0.65:
                existing_strengths.append(f"{req.name} ({rec.proficiency}/5)")
            else:
                missing_skills.append(f"{req.name} (needs {req.required_proficiency}/5)")
        else:
            missing_skills.append(req.name)
    skill_alignment = round(min(100.0, skill_accum * 100.0), 1)

    # 2. Interest Alignment (0..100)
    role_corpus = f"{role.role_name} {role.category} {role.role_description} {' '.join(role.tools_and_technologies)}".lower()
    if profile.interests:
        hits = 0
        for interest in profile.interests:
            tokens = [t for t in interest.lower().replace("/", " ").split() if len(t) > 2]
            if any(tok in role_corpus for tok in tokens) or interest.lower() in role_corpus:
                hits += 1
        interest_alignment = round(min(100.0, (hits / max(1, min(len(profile.interests), 3))) * 100.0), 1)
    else:
        interest_alignment = 35.0

    # 3. Education / Experience Alignment (0..100)
    edu_text = f"{profile.degree} {profile.branch}".lower()
    edu_score = 45.0
    if any(k in edu_text for k in ("computer", "cs", "it", "software", "data", "ai", "engineering", "b.tech", "b.e", "bca", "mca", "b.sc")):
        edu_score += 20.0
    if profile.experience_level == "Intermediate":
        edu_score += 15.0
    elif profile.experience_level == "Advanced":
        edu_score += 25.0
    else:
        edu_score += 8.0
    if profile.projects:
        edu_score += min(10.0, len(profile.projects) * 5.0)
    if profile.internships:
        edu_score += 5.0
    edu_exp_alignment = round(min(100.0, edu_score), 1)

    # 4. Preference Alignment (0..100)
    pref_score = 30.0
    preferred_lower = {p.strip().lower() for p in profile.preferred_roles}
    if role.role_id.lower() in preferred_lower or role.role_name.lower() in preferred_lower:
        pref_score += 55.0
    elif profile.target_role_id == role.role_id:
        pref_score += 55.0
    elif any(tok in role.role_name.lower() for p in preferred_lower for tok in p.split() if len(tok) > 3):
        pref_score += 30.0
    if profile.weekly_learning_hours >= 10:
        pref_score += 15.0
    elif profile.weekly_learning_hours >= 6:
        pref_score += 10.0
    else:
        pref_score += 5.0
    pref_alignment = round(min(100.0, pref_score), 1)

    compatibility = round(
        0.35 * skill_alignment
        + 0.25 * interest_alignment
        + 0.20 * edu_exp_alignment
        + 0.20 * pref_alignment,
        1,
    )
    breakdown = CareerMatchBreakdown(
        skill_alignment=skill_alignment,
        interest_alignment=interest_alignment,
        education_experience_alignment=edu_exp_alignment,
        preference_alignment=pref_alignment,
    )
    return compatibility, breakdown, existing_strengths, required_names, missing_skills


async def generate_career_recommendations(
    profile: StudentProfile,
    skills: List[SkillRecord],
    roles: List[CareerRole],
    personalized_context_json: Optional[str] = None,
) -> Tuple[List[CareerRecommendationItem], str, Optional[str]]:
    candidates: List[CareerRecommendationItem] = []
    for role in roles:
        compat, breakdown, strengths, req_names, missing = compute_career_match(profile, skills, role)
        readiness = calculate_role_readiness(skills, role)
        why = [
            f"Skill alignment is {breakdown.skill_alignment}% across core {role.role_name} competencies.",
            f"Interest alignment ({breakdown.interest_alignment}%) matches your focus areas ({', '.join(profile.interests[:3]) or 'tech'}).",
            f"Education/experience ({breakdown.education_experience_alignment}%) and preferences ({breakdown.preference_alignment}%) support this track.",
        ]
        next_action = (
            f"Take an adaptive assessment on {missing[0].split(' (')[0]} to establish verified baseline."
            if missing
            else f"Start an intermediate portfolio project for {role.role_name}."
        )
        opportunities = list(role.typical_entry_level_responsibilities[:3]) or [
            f"Junior {role.role_name}",
            f"{role.role_name} Intern",
        ]
        next_steps = [
            next_action,
            f"Close priority skill gaps in {', '.join(missing[:2]) or role.role_name} via a targeted project.",
        ]
        candidates.append(
            CareerRecommendationItem(
                role_id=role.role_id,
                role_name=role.role_name,
                category=role.category,
                role_description=role.role_description,
                compatibility_score=compat,
                readiness_score=readiness,
                score_breakdown=breakdown,
                why_recommended=why,
                existing_strengths=strengths,
                required_skills=req_names,
                missing_skills=missing,
                career_opportunities=opportunities,
                recommended_next_steps=next_steps,
                next_recommended_action=next_action,
            )
        )

    candidates.sort(key=lambda c: (c.compatibility_score, c.readiness_score), reverse=True)
    top3 = candidates[:3]

    if not gemini_service.is_configured():
        return top3, "demo_fallback", "GEMINI_API_KEY not configured: using deterministic match rationale."

    try:
        top_payload = [
            {
                "role_id": c.role_id,
                "role_name": c.role_name,
                "compatibility_score": c.compatibility_score,
                "readiness_score": c.readiness_score,
                "score_breakdown": c.score_breakdown.model_dump(),
                "existing_strengths": c.existing_strengths,
                "missing_skills": c.missing_skills,
            }
            for c in top3
        ]
        import json
        student_ctx = (
            f"{anonymize_profile_context(profile)}\n\nMaster Profile Context:\n{personalized_context_json[:4000]}"
            if personalized_context_json
            else anonymize_profile_context(profile)
        )
        prompt = templates.career_recommendation_prompt(
            student_ctx,
            json.dumps(top_payload, indent=2),
        )
        ai_res = await gemini_service.generate_structured(prompt, CareerExplanationsSetAI, timeout_sec=22.0)
        by_id = {e.role_id: e for e in ai_res.explanations}
        enriched: List[CareerRecommendationItem] = []
        for item in top3:
            exp = by_id.get(item.role_id)
            if exp:
                enriched.append(
                    item.model_copy(
                        update={
                            "why_recommended": exp.why_recommended[:4],
                            "next_recommended_action": exp.next_recommended_action,
                        }
                    )
                )
            else:
                enriched.append(item)
        return enriched, "gemini", None
    except Exception as exc:
        logger.warning("Career recommendation Gemini fallback (%s)", exc)
        return top3, "demo_fallback", f"Gemini unavailable ({type(exc).__name__}); using deterministic match rationale."
