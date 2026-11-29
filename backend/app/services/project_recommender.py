"""Portfolio Project, Free Resource Recommender & GitHub Repository Evaluator AI service."""

import json
import logging
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel

from app.prompts import templates
from app.schemas.models import (
    CareerRole,
    FreeResourceItem,
    ProjectEvaluationAI,
    RoleProjectTierItem,
    SkillGapItem,
    StudentProfile,
    UserProjectRecord,
)
from app.services import fallback_engine
from app.services.gemini_service import gemini_service, sanitize_resource_url

logger = logging.getLogger("skilllens.project_recommender")


class ProjectReasonItemAI(BaseModel):
    title: str
    why_recommended: str


class ProjectReasonsSetAI(BaseModel):
    reasons: List[ProjectReasonItemAI]


async def recommend_projects_for_user(
    user_id: str,
    profile: StudentProfile,
    role: CareerRole,
    gaps: List[SkillGapItem],
    new_id_fn,
    difficulty_filter: Optional[str] = None,
    existing_portfolio_titles: Optional[List[str]] = None,
) -> Tuple[List[UserProjectRecord], List[FreeResourceItem], str, Optional[str]]:
    """Recommend curated practical projects and free learning resources tailored to role & skill gaps."""
    candidates: List[RoleProjectTierItem] = []
    if difficulty_filter == "Beginner":
        candidates = list(role.beginner_projects)
    elif difficulty_filter == "Intermediate":
        candidates = list(role.intermediate_projects)
    elif difficulty_filter == "Advanced":
        candidates = list(role.advanced_projects)
    else:
        if profile.experience_level == "Beginner":
            candidates = list(role.beginner_projects) + list(role.intermediate_projects) + list(role.advanced_projects)
        elif profile.experience_level == "Intermediate":
            candidates = list(role.intermediate_projects) + list(role.beginner_projects) + list(role.advanced_projects)
        else:
            candidates = list(role.advanced_projects) + list(role.intermediate_projects) + list(role.beginner_projects)

    # Filter out exact already-completed/existing portfolio project names when possible
    if existing_portfolio_titles and len(candidates) > 2:
        existing_set = {t.strip().lower() for t in existing_portfolio_titles if t.strip()}
        filtered = [c for c in candidates if c.title.strip().lower() not in existing_set]
        if filtered:
            candidates = filtered

    if not candidates:
        candidates = [
            RoleProjectTierItem(
                title=p.title,
                description=p.description,
                difficulty="Intermediate" if p.difficulty not in ("Beginner", "Intermediate", "Advanced") else p.difficulty,  # type: ignore[arg-type]
                technologies=p.skills_covered,
                required_skills=p.skills_covered,
                learning_outcomes=[f"Apply {p.skills_covered[0]} in a practical portfolio project"] if p.skills_covered else [],
                implementation_milestones=["Design schema/architecture", "Implement core features", "Add tests & README"],
            )
            for p in role.suggested_portfolio_projects
        ]

    gap_skills = [g.skill for g in gaps if g.gap > 0]
    default_reasons: Dict[str, str] = {}
    for c in candidates:
        matched_gaps = [s for s in c.required_skills if s in gap_skills]
        if matched_gaps:
            default_reasons[c.title] = (
                f"Directly strengthens {', '.join(matched_gaps[:3])} for your {role.role_name} goal."
            )
        else:
            default_reasons[c.title] = (
                f"Demonstrates applied {', '.join(c.technologies[:3])} mastery for {role.role_name} interviews."
            )

    ai_mode = "demo_fallback"
    ai_note: Optional[str] = None
    if gemini_service.is_configured() and candidates:
        try:
            gaps_summary = ", ".join(f"{g.skill} (gap {g.gap})" for g in gaps[:5] if g.gap > 0) or "General mastery"
            cand_payload = [
                {"title": c.title, "difficulty": c.difficulty, "skills": c.required_skills}
                for c in candidates[:6]
            ]
            prompt = templates.project_recommendation_prompt(
                role.role_name, gaps_summary, json.dumps(cand_payload, indent=2)
            )
            ai_res = await gemini_service.generate_structured(prompt, ProjectReasonsSetAI, timeout_sec=18.0)
            for r in ai_res.reasons:
                if r.title in default_reasons:
                    default_reasons[r.title] = r.why_recommended
            ai_mode = "gemini"
        except Exception as exc:
            logger.warning("Project recommendation Gemini fallback (%s)", exc)
            ai_note = f"Gemini unavailable ({type(exc).__name__}); using deterministic gap alignment."
    else:
        ai_note = "GEMINI_API_KEY not configured: using gap-aligned project catalog."

    records = [
        UserProjectRecord(
            project_id=new_id_fn("proj"),
            user_id=user_id,
            role_id=role.role_id,
            title=c.title,
            description=c.description,
            difficulty=c.difficulty,
            technologies=c.technologies,
            required_skills=c.required_skills,
            learning_outcomes=c.learning_outcomes,
            implementation_milestones=c.implementation_milestones,
            status="recommended",
            why_recommended=default_reasons.get(c.title, ""),
        )
        for c in candidates[:6]
    ]

    free_resources = [
        FreeResourceItem(
            skill=res.skill,
            title=res.title,
            provider=res.provider,
            url=sanitize_resource_url(res.url),
            suggested_search_term=res.search_query,
            resource_type=res.resource_type,
            why_helpful=(
                f"Directly addresses your {res.skill} skill gap for {role.role_name}."
                if res.skill in gap_skills
                else f"Trusted {res.provider} reference for {role.role_name}."
            ),
        )
        for res in role.learning_resources
    ]

    return records, free_resources, ai_mode, ai_note


async def evaluate_github_project(
    role_name: str, repo_data: Dict
) -> Tuple[ProjectEvaluationAI, str, Optional[str]]:
    if not gemini_service.is_configured():
        return (
            fallback_engine.fallback_project_evaluation(role_name, repo_data),
            "demo_fallback",
            "GEMINI_API_KEY not configured: using deterministic static repository rubric.",
        )
    try:
        prompt = templates.project_evaluation_prompt(role_name, json.dumps(repo_data, indent=2))
        res = await gemini_service.generate_structured(prompt, ProjectEvaluationAI, timeout_sec=25.0)
        return res, "gemini", None
    except Exception as exc:
        logger.warning("Project evaluation Gemini fallback (%s)", exc)
        return (
            fallback_engine.fallback_project_evaluation(role_name, repo_data),
            "demo_fallback",
            f"Gemini unavailable ({type(exc).__name__}); using deterministic static rubric.",
        )
