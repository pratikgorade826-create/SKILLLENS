"""Centralized personalization context builder shared across all SkillLens AI & analytic modules."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from app.database import repository as repo
from app.schemas.models import MasterUserProfile


async def build_personalized_context(
    user_id: str,
    feature_type: str = "general",
) -> Dict[str, Any]:
    """
    Build an isolated, authenticated-user-only context dictionary and prompt payload from:
    - Master Profile (AI-synthesized personal, academic, skills, projects, experience)
    - Student Profile & Canonical Skills
    - Latest Assessments
    - Active Roadmap & Task Completion
    - Progress Events & Recommendations
    - Latest Resume & GitHub Metadata
    """
    master: Optional[MasterUserProfile] = await repo.get_master_profile(user_id)
    student = await repo.get_student_profile(user_id)
    skills = await repo.get_user_skills(user_id)
    assessments = await repo.get_user_assessments(user_id, limit=8)
    roadmap = await repo.get_roadmap(user_id)
    projects = await repo.get_user_projects(user_id)
    events = await repo.get_progress_events(user_id, limit=12)
    github_rec = await repo.get_latest_github_profile(user_id)
    resume_rec = await repo.get_latest_user_resume(user_id)
    saved_recs = await repo.get_recommendations(user_id)

    completed_tasks = []
    pending_tasks = []
    if roadmap:
        for wk in roadmap.weeks:
            for t in wk.tasks:
                entry = {"week": wk.week_number, "title": t.title, "skill": t.skill, "status": t.status}
                if t.status == "completed":
                    completed_tasks.append(entry)
                else:
                    pending_tasks.append(entry)

    compact_context: Dict[str, Any] = {
        "feature_type": feature_type,
        "target_role_id": student.target_role_id if student else None,
        "master_profile_version": master.profile_version if master else 0,
        "professional_summary": master.professional_summary if master else "",
        "personal_and_academic": master.personal_and_academic.model_dump() if master else {},
        "technical_skills": (
            [s.model_dump() for s in master.technical_skills[:24]]
            if master
            else [
                {
                    "skill_name": s.name,
                    "proficiency": s.proficiency,
                    "confidence": s.confidence,
                    "verification_status": s.verification_status,
                }
                for s in skills[:20]
            ]
        ),
        "project_portfolio": [p.model_dump() for p in master.project_portfolio[:10]] if master else [],
        "experience_and_achievements": (
            [e.model_dump() for e in master.experience_and_achievements[:10]] if master else []
        ),
        "career_assessment": master.career_assessment.model_dump() if master else {},
        "learning_preferences": master.learning_preferences.model_dump() if master else {},
        "github_summary": {
            "username": github_rec["github_username"] if github_rec else None,
            "repos": [
                {
                    "name": r.get("name"),
                    "languages": r.get("languages_used") or ([r.get("language")] if r.get("language") else []),
                    "frameworks": r.get("detected_frameworks", []),
                    "activity_status": r.get("activity_status"),
                    "description": r.get("description"),
                }
                for r in (github_rec.get("repositories_data") or [])[:8]
            ]
            if github_rec
            else [],
        },
        "resume_filename": resume_rec["original_filename"] if resume_rec else None,
        "assessments": [
            {
                "role": a.target_role_name,
                "skills_tested": a.skills_tested,
                "overall_score": a.overall_score,
                "submitted": a.submitted,
                "submitted_at": a.submitted_at,
            }
            for a in assessments[:6]
        ],
        "roadmap_status": {
            "exists": roadmap is not None,
            "role_name": roadmap.role_name if roadmap else None,
            "duration_weeks": roadmap.duration_weeks if roadmap else None,
            "completed_count": len(completed_tasks),
            "pending_count": len(pending_tasks),
            "next_pending_tasks": pending_tasks[:5],
            "recent_completed_tasks": completed_tasks[-5:],
        },
        "tracked_portfolio_projects": [
            {"title": p.title, "status": p.status, "role_id": p.role_id}
            for p in projects[:10]
        ],
        "top_career_matches": [
            {"role": r.role_name, "compatibility": r.compatibility_score, "readiness": r.readiness_score}
            for r in (saved_recs.recommendations if saved_recs else [])
        ],
        "recent_progress": [
            {"type": e.event_type, "reason": e.reason, "hours": e.hours_logged, "date": e.activity_date}
            for e in events[:8]
        ],
    }

    return {
        "master_profile": master,
        "student_profile": student,
        "skills": skills,
        "assessments": assessments,
        "roadmap": roadmap,
        "projects": projects,
        "events": events,
        "github_record": github_rec,
        "resume_record": resume_rec,
        "compact_context": compact_context,
        "prompt_context_json": json.dumps(compact_context, indent=2),
    }
