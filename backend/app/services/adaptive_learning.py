"""Rule-based Adaptive Learning & Progress Analysis Engine supported by Gemini explanations.
Preserves all completed learning history and adapts only relevant future pending tasks.
"""

import json
import logging
from typing import Dict, List, Optional, Tuple

from app.prompts import templates
from app.schemas.models import (
    LearningRoadmap,
    ProgressAnalysisAI,
    ProgressAnalyticsResponse,
    RoadmapTaskItem,
    RoadmapWeek,
    SkillRecord,
)
from app.services.gemini_service import gemini_service
from app.utils.skills_normalizer import normalize_skill_name

logger = logging.getLogger("skilllens.adaptive_learning")


def _adapt_roadmap_from_skills(
    skills: List[SkillRecord],
    roadmap: LearningRoadmap,
) -> Tuple[LearningRoadmap, int, List[str]]:
    """Adjust only pending future roadmap tasks based on low/strong skill proficiencies."""
    prof_by_skill: Dict[str, float] = {
        normalize_skill_name(s.name): s.proficiency for s in skills
    }
    weak_skills = [k for k, v in prof_by_skill.items() if v <= 2.0]
    strong_skills = [k for k, v in prof_by_skill.items() if v >= 4.0]

    new_weeks: List[RoadmapWeek] = []
    adjusted_count = 0
    adaptive_notes = list(roadmap.adaptive_notes)

    for wk in roadmap.weeks:
        new_tasks: List[RoadmapTaskItem] = []
        for task in wk.tasks:
            if task.status != "pending":
                new_tasks.append(task)
                continue

            sk_norm = normalize_skill_name(task.skill)
            prof = prof_by_skill.get(sk_norm)
            if prof is not None and prof <= 2.0 and task.task_type == "project":
                new_tasks.append(
                    task.model_copy(
                        update={
                            "title": f"Guided Foundation: {sk_norm} Practice",
                            "description": f"Build foundational confidence in {sk_norm} (currently {prof}/5) before open-ended project work.",
                            "task_type": "practice",
                            "adaptive_tag": f"Guided boost ({prof}/5)",
                        }
                    )
                )
                adjusted_count += 1
                continue
            if prof is not None and prof >= 4.0 and task.task_type == "study":
                new_tasks.append(
                    task.model_copy(
                        update={
                            "title": f"Accelerated Build: Applied {sk_norm}",
                            "description": f"You already have {prof}/5 proficiency in {sk_norm}; skip intro study and apply it in a project.",
                            "task_type": "project",
                            "adaptive_tag": f"Accelerated ({prof}/5)",
                        }
                    )
                )
                adjusted_count += 1
                continue

            new_tasks.append(task)
        new_weeks.append(wk.model_copy(update={"tasks": new_tasks}))

    if adjusted_count > 0:
        adaptive_notes.insert(
            0,
            f"Adapted {adjusted_count} pending task(s) based on skill proficiencies while preserving completed tasks.",
        )

    return (
        roadmap.model_copy(update={"weeks": new_weeks, "adaptive_notes": adaptive_notes[:6]}),
        adjusted_count,
        weak_skills or strong_skills,
    )


async def analyze_progress_and_adjust_roadmap(
    role_name: str,
    analytics: ProgressAnalyticsResponse,
    skills: List[SkillRecord],
    roadmap: Optional[LearningRoadmap],
) -> Tuple[ProgressAnalysisAI, Optional[LearningRoadmap], int, str, Optional[str]]:
    """
    Analyze overall learning progress with Gemini AI and adapt pending roadmap tasks
    while preserving completed history.
    """
    adjusted_roadmap = roadmap
    adjusted_count = 0
    if roadmap is not None and skills:
        adjusted_roadmap, adjusted_count, _ = _adapt_roadmap_from_skills(skills, roadmap)

    weak = [s.name for s in skills if s.proficiency <= 2.0]

    def _fallback() -> ProgressAnalysisAI:
        if analytics.total_tasks == 0:
            status = "Getting Started"
            summary = f"You are ready to begin your {role_name} journey. Generate a personalised roadmap to start tracking tasks and learning hours."
        elif analytics.overall_completion_pct >= 60 or analytics.learning_streak_days >= 3:
            status = "Strong Momentum"
            summary = f"You have completed {analytics.completed_tasks}/{analytics.total_tasks} roadmap tasks ({analytics.overall_completion_pct}%) with {analytics.total_learning_hours}h logged."
        elif analytics.completed_tasks > 0:
            status = "Steady Pace"
            summary = f"Completed {analytics.completed_tasks}/{analytics.total_tasks} tasks ({analytics.overall_completion_pct}%) with {analytics.total_learning_hours}h logged."
        else:
            status = "Needs Boost"
            summary = f"Your roadmap has {analytics.pending_tasks} pending tasks. Finishing 1–2 tasks this week will build consistent momentum."

        return ProgressAnalysisAI(
            progress_summary=summary,
            momentum_status=status,  # type: ignore[arg-type]
            strengths_observed=[
                f"{analytics.completed_tasks} task(s) completed ({analytics.total_learning_hours}h logged).",
                f"Active streak: {analytics.learning_streak_days} day(s).",
            ],
            roadmap_adjustments_made=(
                [f"Adapted {adjusted_count} pending task(s) for skills needing reinforcement ({', '.join(weak[:3])})."]
                if adjusted_count > 0
                else ["All completed tasks preserved; continue current week sequence."]
            ),
            next_week_focus=(
                f"Focus on foundational practice in {', '.join(weak[:2])}."
                if weak
                else f"Complete the next pending task on your {role_name} roadmap."
            ),
        )

    if not gemini_service.is_configured():
        return (
            _fallback(),
            adjusted_roadmap,
            adjusted_count,
            "demo_fallback",
            "GEMINI_API_KEY not configured: using deterministic progress analyzer.",
        )

    try:
        analytics_payload = {
            "overall_completion_pct": analytics.overall_completion_pct,
            "completed_tasks": analytics.completed_tasks,
            "in_progress_tasks": analytics.in_progress_tasks,
            "pending_tasks": analytics.pending_tasks,
            "total_tasks": analytics.total_tasks,
            "total_learning_hours": analytics.total_learning_hours,
            "learning_streak_days": analytics.learning_streak_days,
            "adjusted_pending_tasks": adjusted_count,
        }
        skills_payload = [
            {"skill": s.name, "proficiency": s.proficiency} for s in skills[:8]
        ]
        prompt = templates.progress_analysis_prompt(
            role_name=role_name,
            analytics_json=json.dumps(analytics_payload, indent=2),
            skill_profile_json=json.dumps(skills_payload, indent=2),
        )
        ai_res = await gemini_service.generate_structured(prompt, ProgressAnalysisAI, timeout_sec=20.0)
        return ai_res, adjusted_roadmap, adjusted_count, "gemini", None
    except Exception as exc:
        logger.warning("Progress analysis Gemini fallback (%s)", exc)
        return (
            _fallback(),
            adjusted_roadmap,
            adjusted_count,
            "demo_fallback",
            f"Gemini unavailable ({type(exc).__name__}); using deterministic progress analyzer.",
        )
