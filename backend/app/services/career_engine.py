"""What-If Career Readiness & Compatibility Simulator helper."""

from typing import Dict, List

from app.schemas.models import (
    CareerRole,
    SimulatedSkillInput,
    SimulatorSkillDelta,
    SkillEvidenceItem,
    SkillRecord,
    StudentProfile,
)
from app.services.career_matcher import calculate_role_readiness, compute_career_match
from app.utils.skills_normalizer import normalize_skill_name


def run_what_if_simulation(
    profile: StudentProfile,
    skills: List[SkillRecord],
    role: CareerRole,
    simulated_inputs: List[SimulatedSkillInput],
) -> Dict:
    smap: Dict[str, SkillRecord] = {
        normalize_skill_name(s.name).lower(): s for s in skills
    }
    projected_map = dict(smap)
    skills_added: List[str] = []
    skills_improved: List[str] = []

    for sim in simulated_inputs:
        canonical = normalize_skill_name(sim.skill)
        key = canonical.lower()
        existing = smap.get(key)
        if existing is None or existing.proficiency == 0:
            skills_added.append(canonical)
        elif sim.target_proficiency > existing.proficiency:
            skills_improved.append(canonical)

        projected_map[key] = SkillRecord(
            name=canonical,
            normalized_name=key,
            proficiency=sim.target_proficiency,
            confidence=90,
            evidence_sources=["Assessment verified"],
            evidence_items=[
                SkillEvidenceItem(
                    source="Assessment verified",
                    description="Simulated target proficiency",
                    strength="strong",
                    confidence_contribution=90,
                )
            ],
            verification_status="assessment_verified",
            assessment_score=sim.target_proficiency * 20.0,
        )

    projected_skills = list(projected_map.values())
    current_readiness = calculate_role_readiness(skills, role)
    projected_readiness = calculate_role_readiness(projected_skills, role)

    current_compat, _, _, _, _ = compute_career_match(profile, skills, role)
    projected_compat, _, _, _, _ = compute_career_match(profile, projected_skills, role)

    comparison: List[SimulatorSkillDelta] = []
    for req in role.required_skills:
        key = normalize_skill_name(req.name).lower()
        curr = smap[key].proficiency if key in smap else 0.0
        proj = projected_map[key].proficiency if key in projected_map else curr
        if key in projected_map and projected_map[key] is not smap.get(key) and curr == 0:
            status = "added"
        elif proj > curr:
            status = "improved"
        else:
            status = "unchanged"
        comparison.append(
            SimulatorSkillDelta(
                skill=req.name,
                current_proficiency=curr,
                projected_proficiency=proj,
                required_proficiency=req.required_proficiency,
                status=status,  # type: ignore[arg-type]
            )
        )

    return {
        "current_readiness": current_readiness,
        "projected_readiness": projected_readiness,
        "readiness_delta": round(projected_readiness - current_readiness, 1),
        "current_compatibility": current_compat,
        "projected_compatibility": projected_compat,
        "compatibility_delta": round(projected_compat - current_compat, 1),
        "skills_added": skills_added,
        "skills_improved": skills_improved,
        "skill_comparison": comparison,
    }
