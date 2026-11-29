"""Personalised AI Learning Roadmap Generator (4, 8, or 12 weeks) with trusted resource URLs."""

import json
import logging
from typing import Dict, List, Literal, Optional, Tuple

from app.prompts import templates
from app.schemas.models import (
    CareerRole,
    LearningRoadmap,
    RoadmapGenerateAI,
    RoadmapResourceItem,
    RoadmapTaskItem,
    RoadmapWeek,
    SkillGapItem,
    StudentProfile,
)
from app.services.gemini_service import gemini_service, sanitize_resource_url
from app.services.profile_analyzer import anonymize_profile_context

logger = logging.getLogger("skilllens.roadmap_generator")


def _phase_for_week(week: int, duration: int) -> Literal["Foundation", "Applied Practice", "Portfolio & Mastery"]:
    if week <= max(1, duration // 3):
        return "Foundation"
    if week <= max(2, (duration * 2) // 3):
        return "Applied Practice"
    return "Portfolio & Mastery"


def _fallback_roadmap(
    role: CareerRole,
    weekly_hours: int,
    duration_weeks: Literal[4, 8, 12],
    gaps: List[SkillGapItem],
) -> RoadmapGenerateAI:
    priority_skills = [g.skill for g in gaps if g.gap > 0] or [r.name for r in role.required_skills]
    res_by_skill: Dict[str, List[RoadmapResourceItem]] = {}
    for res in role.learning_resources:
        safe_url = sanitize_resource_url(res.url)
        res_by_skill.setdefault(res.skill.lower(), []).append(
            RoadmapResourceItem(
                title=res.title,
                provider=res.provider,
                url=safe_url,
                suggested_search_term=res.search_query,
                resource_type=res.resource_type,
            )
        )

    projects_pool = [
        p.title for p in (role.beginner_projects + role.intermediate_projects + role.advanced_projects)
    ] or [p.title for p in role.suggested_portfolio_projects] or [f"{role.role_name} Portfolio Project"]

    weeks: List[RoadmapWeek] = []
    for w in range(1, duration_weeks + 1):
        skill = priority_skills[(w - 1) % len(priority_skills)]
        secondary = priority_skills[w % len(priority_skills)] if len(priority_skills) > 1 else skill
        phase = _phase_for_week(w, duration_weeks)
        proj = projects_pool[(w - 1) % len(projects_pool)]

        study_hrs = round(max(1.0, weekly_hours * 0.35), 1)
        practice_hrs = round(max(1.0, weekly_hours * 0.40), 1)
        proj_hrs = round(max(1.0, weekly_hours - study_hrs - practice_hrs), 1)

        tasks = [
            RoadmapTaskItem(
                task_id=f"w{w}-t1",
                title=f"Core Concepts: {skill}",
                description=f"Study core {skill} principles, syntax, and patterns aligned with {role.role_name}.",
                skill=skill,
                task_type="study",
                estimated_hours=study_hrs,
                status="pending",
            ),
            RoadmapTaskItem(
                task_id=f"w{w}-t2",
                title=f"Guided Practice Lab: {skill}",
                description=f"Solve 6-8 hands-on exercises applying {skill} to realistic {role.role_name} scenarios.",
                skill=skill,
                task_type="practice",
                estimated_hours=practice_hrs,
                status="pending",
            ),
            RoadmapTaskItem(
                task_id=f"w{w}-t3",
                title=f"Milestone Build: {proj} ({secondary} integration)",
                description=f"Implement and document a verifiable deliverable for '{proj}' using {skill}.",
                skill=skill,
                task_type="project" if w % 2 == 1 else "assessment",
                estimated_hours=proj_hrs,
                status="pending",
            ),
        ]

        resources = res_by_skill.get(
            skill.lower(),
            [
                RoadmapResourceItem(
                    title=f"{skill} Official Documentation & Guided Practice",
                    provider="Trusted Documentation",
                    url=None,
                    suggested_search_term=f"{skill} official tutorial {role.role_name}",
                    resource_type="Search Guide",
                )
            ],
        )

        weeks.append(
            RoadmapWeek(
                week_number=w,
                phase=phase,
                learning_focus=f"{skill} Mastery & Applied {secondary}",
                learning_objectives=[
                    f"Build verifiable fluency in {skill} toward {role.role_name} standards",
                    f"Deliver practical evidence combining {skill} and {secondary}",
                ],
                skills_to_develop=[skill] if skill == secondary else [skill, secondary],
                tasks=tasks,
                estimated_hours=float(weekly_hours),
                resources=resources,
                practical_exercises=[
                    f"Complete structured {skill} problem set with documented test cases",
                    f"Push clean commit & README update demonstrating {skill}",
                ],
                projects=[proj],
                completion_criteria=[
                    f"Complete all {len(tasks)} scheduled tasks (~{weekly_hours}h total)",
                    f"Verify '{proj}' or practice deliverable for {skill}",
                ],
                milestone=f"Week {w} Milestone: Complete {skill} exercises & '{proj}' checkpoint",
            )
        )

    return RoadmapGenerateAI(
        roadmap_summary=(
            f"Personalised {duration_weeks}-week {role.role_name} roadmap paced at {weekly_hours} hrs/week, "
            f"prioritizing your highest-impact skill gaps."
        ),
        weeks=weeks,
    )


async def generate_learning_roadmap(
    user_id: str,
    profile: StudentProfile,
    role: CareerRole,
    weekly_hours: int,
    duration_weeks: Literal[4, 8, 12],
    gaps: List[SkillGapItem],
    roadmap_id: str,
    personalized_context_json: Optional[str] = None,
) -> LearningRoadmap:
    ai_mode = "demo_fallback"
    ai_note: Optional[str] = None

    if not gemini_service.is_configured():
        ai_roadmap = _fallback_roadmap(role, weekly_hours, duration_weeks, gaps)
        ai_note = "GEMINI_API_KEY not configured: generated deterministic gap-prioritized roadmap."
    else:
        try:
            gaps_payload = [
                {
                    "skill": g.skill,
                    "classification": g.classification,
                    "current": g.current_proficiency,
                    "required": g.required_proficiency,
                    "priority": g.priority,
                }
                for g in gaps[:8]
            ]
            curated = [r.model_dump() for r in role.learning_resources]
            student_ctx = (
                f"{anonymize_profile_context(profile)}\n\nMaster Profile Context:\n{personalized_context_json[:4000]}"
                if personalized_context_json
                else anonymize_profile_context(profile)
            )
            prompt = templates.roadmap_generation_prompt(
                student_context=student_ctx,
                role_name=role.role_name,
                weekly_hours=weekly_hours,
                duration_weeks=duration_weeks,
                gaps_json=json.dumps(gaps_payload, indent=2),
                curated_resources_json=json.dumps(curated, indent=2),
            )
            ai_roadmap = await gemini_service.generate_structured(
                prompt, RoadmapGenerateAI, timeout_sec=32.0
            )
            if len(ai_roadmap.weeks) != duration_weeks:
                raise ValueError(f"Expected {duration_weeks} weeks, got {len(ai_roadmap.weeks)}")
            # Sanitize every resource URL strictly against trusted allowlist
            sanitized_weeks: List[RoadmapWeek] = []
            for idx, wk in enumerate(ai_roadmap.weeks):
                safe_res = [
                    r.model_copy(update={"url": sanitize_resource_url(r.url)})
                    for r in wk.resources
                ]
                fixed_tasks = [
                    t.model_copy(
                        update={
                            "task_id": t.task_id or f"w{idx + 1}-t{t_idx + 1}",
                            "status": "pending",
                            "hours_logged": 0.0,
                        }
                    )
                    for t_idx, t in enumerate(wk.tasks)
                ]
                sanitized_weeks.append(
                    wk.model_copy(
                        update={
                            "week_number": idx + 1,
                            "phase": _phase_for_week(idx + 1, duration_weeks),
                            "resources": safe_res,
                            "tasks": fixed_tasks,
                        }
                    )
                )
            ai_roadmap = ai_roadmap.model_copy(update={"weeks": sanitized_weeks})
            ai_mode = "gemini"
        except Exception as exc:
            logger.warning("Roadmap Gemini fallback (%s)", exc)
            ai_roadmap = _fallback_roadmap(role, weekly_hours, duration_weeks, gaps)
            ai_note = f"Gemini unavailable ({type(exc).__name__}); generated deterministic gap-prioritized roadmap."

    return LearningRoadmap(
        roadmap_id=roadmap_id,
        user_id=user_id,
        role_id=role.role_id,
        role_name=role.role_name,
        weekly_hours=weekly_hours,
        duration_weeks=duration_weeks,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        roadmap_summary=ai_roadmap.roadmap_summary,
        weeks=ai_roadmap.weeks,
    )
