"""Learning Roadmap, Task Persistence, Progress Analytics, and Dashboard routes."""

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.database import repository as repo
from app.schemas.models import (
    CompleteTaskRequest,
    DashboardResponse,
    LearningRoadmap,
    ProgressAnalysisResponse,
    ProgressAnalyticsResponse,
    RoadmapGenerateRequest,
    SkillEvidenceItem,
    TaskStatusUpdateRequest,
    utc_now_iso,
)
from app.services import adaptive_learning, career_matcher, roadmap_generator, skill_analyzer
from app.services.personalization_service import build_personalized_context
from app.utils.auth import require_completed_onboarding
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name

router = APIRouter(tags=["Roadmap, Progress & Dashboard"])


def _compute_streak_days(events) -> int:
    """Accurately compute consecutive active UTC days ending today or yesterday."""
    if not events:
        return 0
    active_dates = sorted({e.activity_date for e in events if e.activity_date}, reverse=True)
    if not active_dates:
        return 0
    today = date.today()
    latest = date.fromisoformat(active_dates[0])
    if (today - latest).days > 1:
        return 0
    streak = 0
    cursor = latest
    date_set = {date.fromisoformat(d) for d in active_dates}
    while cursor in date_set:
        streak += 1
        cursor = cursor - timedelta(days=1)
    return streak


def _build_progress_analytics(
    user_id: str,
    roadmap: Optional[LearningRoadmap],
    skills,
    events,
    assessments=None,
) -> ProgressAnalyticsResponse:
    completed_tasks = 0
    in_progress_tasks = 0
    pending_tasks = 0
    total_tasks = 0
    milestones_completed = 0
    total_milestones = len(roadmap.weeks) if roadmap else 0
    weekly_hours: List[Dict[str, Any]] = []

    if roadmap:
        for wk in roadmap.weeks:
            wk_logged = 0.0
            wk_done = 0
            for t in wk.tasks:
                total_tasks += 1
                if t.status == "completed":
                    completed_tasks += 1
                    wk_done += 1
                elif t.status == "in_progress":
                    in_progress_tasks += 1
                else:
                    pending_tasks += 1
                wk_logged += t.hours_logged
            if wk.tasks and wk_done == len(wk.tasks):
                milestones_completed += 1
            weekly_hours.append(
                {
                    "week": f"W{wk.week_number}",
                    "focus": wk.learning_focus,
                    "planned_hours": wk.estimated_hours,
                    "logged_hours": round(wk_logged, 1),
                    "completed_tasks": wk_done,
                    "total_tasks": len(wk.tasks),
                }
            )

    overall_pct = round((completed_tasks / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0
    total_hours = round(
        sum(e.hours_logged for e in events if e.hours_logged > 0), 1
    )
    streak = _compute_streak_days(events)

    skill_summary = [
        {
            "skill": s.name,
            "proficiency": s.proficiency,
            "claimed_proficiency": s.claimed_proficiency,
            "demonstrated_proficiency": s.demonstrated_proficiency,
            "confidence": s.confidence,
            "status": s.verification_status,
        }
        for s in skills[:10]
    ]

    score_hist = [
        {
            "date": (a.submitted_at or a.created_at)[:10],
            "score": a.overall_score,
            "role": a.target_role_name,
            "skills": ", ".join(a.skills_tested[:3]),
        }
        for a in (assessments or [])
        if a.submitted and a.overall_score is not None
    ]

    return ProgressAnalyticsResponse(
        user_id=user_id,
        overall_completion_pct=overall_pct,
        completed_tasks=completed_tasks,
        in_progress_tasks=in_progress_tasks,
        pending_tasks=pending_tasks,
        total_tasks=total_tasks,
        milestones_completed=milestones_completed,
        total_milestones=total_milestones,
        total_learning_hours=total_hours,
        learning_streak_days=streak,
        weekly_learning_hours=weekly_hours,
        assessment_score_history=list(reversed(score_hist)),
        skill_improvement_summary=skill_summary,
        recent_events=events[:12],
    )


async def _update_task_status_impl(
    user_id: str,
    task_id: str,
    status_val: str,
    hours_spent: Optional[float],
) -> Dict[str, Any]:
    roadmap = await repo.get_roadmap(user_id)
    if roadmap is None:
        raise HTTPException(
            status_code=404,
            detail="No learning roadmap found. Generate a roadmap first.",
        )

    role = await repo.get_role_by_id(roadmap.role_id)
    before_skills = await repo.get_user_skills(user_id)
    prev_readiness = career_matcher.calculate_role_readiness(before_skills, role) if role else 0.0

    target_task = None
    updated_weeks = []
    for wk in roadmap.weeks:
        updated_tasks = []
        for t in wk.tasks:
            if t.task_id == task_id:
                logged = (
                    hours_spent
                    if hours_spent is not None
                    else (t.estimated_hours if status_val == "completed" else t.hours_logged)
                )
                target_task = t.model_copy(
                    update={
                        "status": status_val,
                        "hours_logged": logged if status_val != "pending" else 0.0,
                        "completed_at": utc_now_iso() if status_val == "completed" else None,
                    }
                )
                updated_tasks.append(target_task)
            else:
                updated_tasks.append(t)
        updated_weeks.append(wk.model_copy(update={"tasks": updated_tasks}))

    if target_task is None:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found in roadmap.")

    updated_roadmap = roadmap.model_copy(update={"weeks": updated_weeks})
    await repo.save_roadmap(updated_roadmap)

    updated_skills = before_skills
    affected: List[str] = []
    if status_val == "completed":
        canon = normalize_skill_name(target_task.skill)
        if canon:
            norm = canon.lower()
            by_norm = {s.normalized_name: s for s in before_skills}
            existing = by_norm.get(norm)
            current_prof = existing.proficiency if existing else 0.0
            boosted = round(min(5.0, max(current_prof + 0.4, 2.5)), 1)
            ev = SkillEvidenceItem(
                source="Project evidence" if target_task.task_type == "project" else "Resume evidence",
                description=f"Completed roadmap task '{target_task.title}'.",
                strength="moderate",
                confidence_contribution=70 if target_task.task_type == "project" else 60,
            )
            merged = merge_skill_record(existing, canon, ev, proficiency_hint=boosted)
            if target_task.task_type == "project":
                merged.project_evidence_score = max(merged.project_evidence_score or 0.0, 72.0)
            else:
                merged.verified_evidence_score = max(merged.verified_evidence_score or 0.0, 65.0)
            by_norm[norm] = merged
            updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
            affected.append(canon)

    new_readiness = career_matcher.calculate_role_readiness(updated_skills, role) if role else prev_readiness
    event = await repo.log_progress_event(
        user_id=user_id,
        event_type="roadmap_task",
        reason=f"Marked '{target_task.title}' as {status_val.replace('_', ' ')}",
        previous_readiness=prev_readiness,
        new_readiness=new_readiness,
        hours_logged=target_task.hours_logged if status_val == "completed" else 0.0,
        skills_affected=affected,
    )

    skills = await repo.get_user_skills(user_id)
    events = await repo.get_progress_events(user_id)
    assessments = await repo.get_user_assessments(user_id)
    analytics = _build_progress_analytics(user_id, updated_roadmap, updated_skills, events, assessments)
    await repo.upsert_user_progress_snapshot(user_id, analytics.model_dump())

    return {
        "roadmap": updated_roadmap,
        "updated_task": target_task,
        "event": event,
        "analytics": analytics,
    }


# ---------------------------------------------------------------------------
# Roadmap Routes (/api/v1/roadmap/*)
# ---------------------------------------------------------------------------

@router.get("/roadmap")
async def get_roadmap(user_id: str = Depends(require_completed_onboarding)):
    roadmap = await repo.get_roadmap(user_id)
    if roadmap is None:
        return {"exists": False, "roadmap": None}
    return {"exists": True, "roadmap": roadmap}


@router.post("/roadmap/generate", response_model=LearningRoadmap)
async def generate_roadmap(
    payload: RoadmapGenerateRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    ctx = await build_personalized_context(user_id, feature_type="roadmap")
    profile = ctx["student_profile"]
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")

    role_id = payload.role_id or profile.target_role_id or "data-analyst"
    role = await repo.get_role_by_id(role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Career role '{role_id}' not found.")

    weekly_hours = payload.weekly_hours or profile.weekly_learning_hours or 10
    profile.target_role_id = role.role_id
    profile.weekly_learning_hours = weekly_hours
    profile.target_duration_weeks = payload.duration_weeks
    await repo.save_student_profile(user_id, profile)

    skills = ctx["skills"]
    gap_report = await skill_analyzer.analyze_skill_gaps(
        user_id, skills, role, include_ai_explanation=False
    )

    roadmap = await roadmap_generator.generate_learning_roadmap(
        user_id=user_id,
        profile=profile,
        role=role,
        weekly_hours=weekly_hours,
        duration_weeks=payload.duration_weeks,
        gaps=gap_report.items,
        roadmap_id=repo.new_id("map"),
        personalized_context_json=ctx["prompt_context_json"],
    )
    await repo.save_roadmap(roadmap)
    return roadmap


@router.put("/roadmap/task/{task_id}")
async def update_roadmap_task_status(
    task_id: str,
    payload: TaskStatusUpdateRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    return await _update_task_status_impl(user_id, task_id, payload.status, payload.hours_spent)


# ---------------------------------------------------------------------------
# Progress Routes (/api/v1/progress/*)
# ---------------------------------------------------------------------------

@router.get("/progress", response_model=ProgressAnalyticsResponse)
async def get_progress(user_id: str = Depends(require_completed_onboarding)):
    roadmap = await repo.get_roadmap(user_id)
    skills = await repo.get_user_skills(user_id)
    events = await repo.get_progress_events(user_id)
    assessments = await repo.get_user_assessments(user_id)
    analytics = _build_progress_analytics(user_id, roadmap, skills, events, assessments)
    await repo.upsert_user_progress_snapshot(user_id, analytics.model_dump())
    return analytics


@router.post("/progress/complete-task")
async def complete_task(
    payload: CompleteTaskRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    return await _update_task_status_impl(user_id, payload.task_id, "completed", payload.hours_spent)


@router.get("/progress/analytics", response_model=ProgressAnalyticsResponse)
async def get_progress_analytics(user_id: str = Depends(require_completed_onboarding)):
    return await get_progress(user_id=user_id)


@router.post("/progress/analyze", response_model=ProgressAnalysisResponse)
async def analyze_progress_and_adapt(user_id: str = Depends(require_completed_onboarding)):
    ctx = await build_personalized_context(user_id, feature_type="progress")
    profile = ctx["student_profile"]
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    roadmap = ctx["roadmap"]
    skills = ctx["skills"]
    events = ctx["events"]
    assessments = ctx["assessments"]
    analytics = _build_progress_analytics(user_id, roadmap, skills, events, assessments)

    role = await repo.get_role_by_id(
        (roadmap.role_id if roadmap else None) or profile.target_role_id or "data-analyst"
    )
    role_name = role.role_name if role else "Target Tech Role"

    analysis, adjusted_roadmap, adj_count, ai_mode, ai_note = (
        await adaptive_learning.analyze_progress_and_adjust_roadmap(
            role_name=role_name,
            analytics=analytics,
            skills=skills,
            roadmap=roadmap,
        )
    )

    roadmap_updated = False
    if adjusted_roadmap is not None and adj_count > 0:
        await repo.save_roadmap(adjusted_roadmap)
        roadmap_updated = True
        readiness = career_matcher.calculate_role_readiness(skills, role) if role else 0.0
        await repo.log_progress_event(
            user_id=user_id,
            event_type="adaptive",
            reason=f"AI Progress Analyzer adjusted {adj_count} upcoming pending task(s)",
            previous_readiness=readiness,
            new_readiness=readiness,
        )

    return ProgressAnalysisResponse(
        user_id=user_id,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        analysis=analysis,
        roadmap_updated=roadmap_updated,
        adjusted_tasks_count=adj_count,
    )


# ---------------------------------------------------------------------------
# Main Dashboard (/api/v1/dashboard)
# ---------------------------------------------------------------------------

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(user_id: str = Depends(require_completed_onboarding)):
    user_doc = await repo.get_user_by_id(user_id)
    ctx = await build_personalized_context(user_id, feature_type="dashboard")
    profile = ctx["student_profile"]
    if user_doc is None or profile is None:
        raise HTTPException(status_code=404, detail="User profile not found.")

    user_pub = repo.user_doc_to_public(user_doc)
    master_profile = ctx["master_profile"]
    skills = ctx["skills"]
    roadmap = ctx["roadmap"]
    saved_recs = await repo.get_recommendations(user_id)
    events = ctx["events"]
    assessments = ctx["assessments"]

    role = (
        await repo.get_role_by_id(profile.target_role_id)
        if profile.target_role_id
        else None
    )
    readiness = career_matcher.calculate_role_readiness(skills, role) if role else None
    top_career = saved_recs.recommendations[0] if (saved_recs and saved_recs.recommendations) else None

    analytics = _build_progress_analytics(user_id, roadmap, skills, events, assessments)
    is_new_user = (
        not profile.onboarding_completed
        and roadmap is None
        and len(skills) == 0
    )

    # Determine real, contextual next recommended action
    if not profile.onboarding_completed:
        next_action = {
            "title": "Complete Your 6-Step Onboarding",
            "description": "Tell SkillLens about your education, technical skills, interests, and weekly availability.",
            "route": "/onboarding",
        }
    elif saved_recs is None:
        next_action = {
            "title": "Run AI Career Intelligence",
            "description": "Discover your top 3 career matches grounded in your profile and skills.",
            "route": "/careers",
        }
    elif roadmap is None:
        next_action = {
            "title": "Generate Your Personalised Learning Roadmap",
            "description": "Create a 4, 8, or 12-week plan fitted to your weekly learning hours.",
            "route": "/roadmap",
        }
    elif analytics.pending_tasks > 0:
        next_action = {
            "title": f"Continue Roadmap ({analytics.pending_tasks} tasks remaining)",
            "description": f"You have completed {analytics.completed_tasks}/{analytics.total_tasks} tasks ({analytics.overall_completion_pct}%).",
            "route": "/roadmap",
        }
    else:
        next_action = {
            "title": "Tackle a Recommended Portfolio Project",
            "description": "Build a practical project aligned to your target career goals.",
            "route": "/projects",
        }

    roadmap_summary = (
        {
            "roadmap_id": roadmap.roadmap_id,
            "role_name": roadmap.role_name,
            "duration_weeks": roadmap.duration_weeks,
            "weekly_hours": roadmap.weekly_hours,
            "completion_pct": analytics.overall_completion_pct,
        }
        if roadmap
        else None
    )

    return DashboardResponse(
        user=user_pub,
        profile=profile,
        profile_completion_pct=profile.profile_completion_pct,
        is_new_user_state=is_new_user,
        master_profile=master_profile,
        target_role=role,
        readiness_score=readiness,
        top_career_recommendation=top_career,
        skill_proficiency_overview=skills,
        roadmap_summary=roadmap_summary,
        weekly_learning_progress=analytics.weekly_learning_hours,
        completed_tasks=analytics.completed_tasks,
        pending_tasks=analytics.pending_tasks,
        recommended_next_action=next_action,
        recent_achievements=events[:8],
        assessment_history=assessments[:6],
    )
