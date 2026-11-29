"""SQLite data access layer for SkillLens (compatible with DB Browser for SQLite)."""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database.sqlite_db import db_manager, get_database
from app.schemas.models import (
    AssessmentHistoryItem,
    CareerRecommendResponse,
    CareerRole,
    ChatMessageItem,
    CombinedProfileAnalysisResponse,
    LearningRoadmap,
    MasterUserProfile,
    ProfileAnalysisListItem,
    ProgressEvent,
    ProjectEvaluationResult,
    SkillEvidenceItem,
    SkillGapReport,
    SkillRecord,
    StudentProfile,
    UserProjectRecord,
    UserPublic,
    utc_now_iso,
)
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def compute_profile_completion(profile: StudentProfile) -> int:
    """Compute genuine profile completion percentage (0..100) from completed onboarding fields."""
    checks = [
        bool(profile.full_name and profile.email),
        bool(profile.degree and profile.branch and profile.college),
        bool(
            profile.technical_skills
            or profile.programming_languages
            or profile.frameworks
            or profile.databases
            or profile.tools
        ),
        len(profile.interests) > 0,
        bool(profile.experience_level and (profile.projects or profile.internships)),
        bool((profile.preferred_roles or profile.target_role_id) and profile.weekly_learning_hours),
    ]
    return int(round((sum(1 for c in checks if c) / len(checks)) * 100))


# ---------------------------------------------------------------------------
# Users & Profile
# ---------------------------------------------------------------------------

async def create_user(full_name: str, email: str, password_hash: str) -> Dict[str, Any]:
    conn = await get_database()
    now = utc_now_iso()
    user_id = new_id("usr")
    email_norm = email.strip().lower()
    profile = StudentProfile(
        user_id=user_id,
        full_name=full_name.strip(),
        email=email_norm,
        created_at=now,
        updated_at=now,
    )
    profile.profile_completion_pct = compute_profile_completion(profile)
    profile_dict = profile.model_dump()

    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO users (
                user_id, full_name, email, password_hash,
                degree, branch, college, target_role_id,
                weekly_learning_hours, experience_level,
                onboarding_completed, profile_completion_pct,
                profile_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                full_name.strip(),
                email_norm,
                password_hash,
                profile.degree,
                profile.branch,
                profile.college,
                profile.target_role_id,
                profile.weekly_learning_hours,
                profile.experience_level,
                int(profile.onboarding_completed),
                profile.profile_completion_pct,
                json.dumps(profile_dict),
                now,
                now,
            ),
        )
        conn.commit()

    return {
        "user_id": user_id,
        "full_name": full_name.strip(),
        "email": email_norm,
        "password_hash": password_hash,
        "profile": profile_dict,
        "created_at": now,
        "updated_at": now,
    }


def _row_to_user_dict(row) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    keys = row.keys()
    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "password_hash": row["password_hash"],
        "profile": json.loads(row["profile_json"]),
        "has_master_profile": bool(row["master_profile_version"]) if "master_profile_version" in keys else False,
        "master_profile_version": int(row["master_profile_version"] or 0) if "master_profile_version" in keys else 0,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


async def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            """
            SELECT u.*, mp.profile_version AS master_profile_version
            FROM users u
            LEFT JOIN master_profiles mp ON mp.user_id = u.user_id
            WHERE u.email = ?
            """,
            (email.strip().lower(),),
        ).fetchone()
    return _row_to_user_dict(row)


async def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            """
            SELECT u.*, mp.profile_version AS master_profile_version
            FROM users u
            LEFT JOIN master_profiles mp ON mp.user_id = u.user_id
            WHERE u.user_id = ?
            """,
            (user_id,),
        ).fetchone()
    return _row_to_user_dict(row)


def user_doc_to_public(doc: Dict[str, Any]) -> UserPublic:
    prof_data = doc.get("profile") or {}
    pct = int(prof_data.get("profile_completion_pct", 0))
    completed = bool(prof_data.get("onboarding_completed", False))
    has_master = bool(doc.get("has_master_profile", False))
    return UserPublic(
        user_id=doc["user_id"],
        full_name=doc["full_name"],
        email=doc["email"],
        profile_completed=completed and has_master,
        has_master_profile=has_master,
        master_profile_version=int(doc.get("master_profile_version", 0)),
        profile_completion_pct=pct,
        created_at=doc.get("created_at", utc_now_iso()),
    )


async def get_student_profile(user_id: str) -> Optional[StudentProfile]:
    doc = await get_user_by_id(user_id)
    if not doc:
        return None
    raw_profile = doc.get("profile") or {
        "user_id": user_id,
        "full_name": doc.get("full_name", "Student"),
        "email": doc.get("email", ""),
    }
    profile = StudentProfile.model_validate(raw_profile)
    profile.profile_completion_pct = compute_profile_completion(profile)
    return profile


async def save_student_profile(user_id: str, profile: StudentProfile) -> StudentProfile:
    conn = await get_database()
    profile.updated_at = utc_now_iso()
    profile.profile_completion_pct = compute_profile_completion(profile)
    with db_manager.lock():
        conn.execute(
            """
            UPDATE users SET
                full_name = ?,
                degree = ?,
                branch = ?,
                college = ?,
                target_role_id = ?,
                weekly_learning_hours = ?,
                experience_level = ?,
                onboarding_completed = ?,
                profile_completion_pct = ?,
                profile_json = ?,
                updated_at = ?
            WHERE user_id = ?
            """,
            (
                profile.full_name,
                profile.degree,
                profile.branch,
                profile.college,
                profile.target_role_id,
                profile.weekly_learning_hours,
                profile.experience_level,
                int(profile.onboarding_completed),
                profile.profile_completion_pct,
                json.dumps(profile.model_dump()),
                profile.updated_at,
                user_id,
            ),
        )
        conn.commit()
    return profile


async def sync_self_reported_skills(user_id: str, profile: StudentProfile) -> List[SkillRecord]:
    current_skills = await get_user_skills(user_id)
    by_norm = {s.normalized_name: s for s in current_skills}

    entries: List[tuple[str, float]] = []
    for t in profile.technical_skills:
        entries.append((t.name, t.proficiency))
    for name in (
        profile.programming_languages
        + profile.frameworks
        + profile.databases
        + profile.tools
    ):
        entries.append((name, 2.0))

    seen_in_sync = set()
    for raw_name, prof in entries:
        canon = normalize_skill_name(raw_name)
        if not canon:
            continue
        norm = canon.lower()
        if norm in seen_in_sync:
            continue
        seen_in_sync.add(norm)
        ev = SkillEvidenceItem(
            source="Self-reported",
            description=f"Self-reported during onboarding/profile setup ({prof}/5).",
            strength="weak",
            confidence_contribution=30,
        )
        existing = by_norm.get(norm)
        merged = merge_skill_record(existing, canon, ev, proficiency_hint=prof)
        merged.claimed_proficiency = prof
        by_norm[norm] = merged

    for proj in profile.projects:
        for tech in proj.technologies:
            canon = normalize_skill_name(tech)
            if not canon:
                continue
            norm = canon.lower()
            ev = SkillEvidenceItem(
                source="Project evidence",
                description=f"Applied in student project '{proj.title}'.",
                strength="moderate",
                confidence_contribution=68,
            )
            merged = merge_skill_record(by_norm.get(norm), canon, ev, proficiency_hint=2.8)
            merged.project_evidence_score = max(merged.project_evidence_score or 0.0, 68.0)
            by_norm[norm] = merged

    return await save_user_skills(user_id, list(by_norm.values()))


# ---------------------------------------------------------------------------
# Career Roles Catalogue
# ---------------------------------------------------------------------------

async def get_all_roles() -> List[CareerRole]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute("SELECT data_json FROM career_roles ORDER BY rowid").fetchall()
    return [CareerRole.model_validate(json.loads(r["data_json"])) for r in rows]


async def get_role_by_id(role_id: str) -> Optional[CareerRole]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT data_json FROM career_roles WHERE role_id = ?", (role_id,)
        ).fetchone()
    return CareerRole.model_validate(json.loads(row["data_json"])) if row else None


# ---------------------------------------------------------------------------
# Skills Table
# ---------------------------------------------------------------------------

async def get_user_skills(user_id: str) -> List[SkillRecord]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            "SELECT record_json FROM skills WHERE user_id = ? ORDER BY confidence DESC, proficiency DESC",
            (user_id,),
        ).fetchall()
    return [SkillRecord.model_validate(json.loads(r["record_json"])) for r in rows]


async def save_user_skills(user_id: str, skills: List[SkillRecord]) -> List[SkillRecord]:
    conn = await get_database()
    skills_sorted = sorted(skills, key=lambda s: (s.confidence, s.proficiency), reverse=True)
    now = utc_now_iso()
    with db_manager.lock():
        conn.execute("DELETE FROM skills WHERE user_id = ?", (user_id,))
        for s in skills_sorted:
            conn.execute(
                """
                INSERT INTO skills (
                    user_id, normalized_name, name, proficiency, confidence,
                    verification_status, assessment_score, record_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    s.normalized_name,
                    s.name,
                    s.proficiency,
                    s.confidence,
                    s.verification_status,
                    s.assessment_score,
                    json.dumps(s.model_dump()),
                    now,
                ),
            )
        conn.commit()
    return skills_sorted


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Career Recommendations & Skill Gap Reports
# ---------------------------------------------------------------------------

async def save_recommendations(user_id: str, resp: CareerRecommendResponse) -> None:
    conn = await get_database()
    top = resp.recommendations[0] if resp.recommendations else None
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO career_recommendations (
                user_id, top_role_name, top_compatibility_score, data_json, generated_at
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                top_role_name = excluded.top_role_name,
                top_compatibility_score = excluded.top_compatibility_score,
                data_json = excluded.data_json,
                generated_at = excluded.generated_at
            """,
            (
                user_id,
                top.role_name if top else None,
                top.compatibility_score if top else None,
                json.dumps(resp.model_dump()),
                resp.generated_at,
            ),
        )
        conn.commit()


async def get_recommendations(user_id: str) -> Optional[CareerRecommendResponse]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT data_json FROM career_recommendations WHERE user_id = ?", (user_id,)
        ).fetchone()
    return CareerRecommendResponse.model_validate(json.loads(row["data_json"])) if row else None


async def save_skill_gap_report(report: SkillGapReport) -> None:
    conn = await get_database()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO skill_gap_reports (
                user_id, role_id, role_name, readiness_score, data_json, generated_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, role_id) DO UPDATE SET
                role_name = excluded.role_name,
                readiness_score = excluded.readiness_score,
                data_json = excluded.data_json,
                generated_at = excluded.generated_at
            """,
            (
                report.user_id,
                report.role_id,
                report.role_name,
                report.readiness_score,
                json.dumps(report.model_dump()),
                report.generated_at,
            ),
        )
        conn.commit()


async def get_skill_gap_report(user_id: str, role_id: str) -> Optional[SkillGapReport]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT data_json FROM skill_gap_reports WHERE user_id = ? AND role_id = ?",
            (user_id, role_id),
        ).fetchone()
    return SkillGapReport.model_validate(json.loads(row["data_json"])) if row else None


# ---------------------------------------------------------------------------
# Roadmaps Table
# ---------------------------------------------------------------------------

async def save_roadmap(roadmap: LearningRoadmap) -> None:
    conn = await get_database()
    roadmap.updated_at = utc_now_iso()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO roadmaps (
                roadmap_id, user_id, role_id, role_name, weekly_hours,
                duration_weeks, data_json, generated_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                roadmap_id = excluded.roadmap_id,
                role_id = excluded.role_id,
                role_name = excluded.role_name,
                weekly_hours = excluded.weekly_hours,
                duration_weeks = excluded.duration_weeks,
                data_json = excluded.data_json,
                generated_at = excluded.generated_at,
                updated_at = excluded.updated_at
            """,
            (
                roadmap.roadmap_id,
                roadmap.user_id,
                roadmap.role_id,
                roadmap.role_name,
                roadmap.weekly_hours,
                roadmap.duration_weeks,
                json.dumps(roadmap.model_dump()),
                roadmap.generated_at,
                roadmap.updated_at,
            ),
        )
        conn.commit()


async def get_roadmap(user_id: str) -> Optional[LearningRoadmap]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT data_json FROM roadmaps WHERE user_id = ?", (user_id,)
        ).fetchone()
    return LearningRoadmap.model_validate(json.loads(row["data_json"])) if row else None


# ---------------------------------------------------------------------------
# Projects Table
# ---------------------------------------------------------------------------

async def save_user_projects(user_id: str, projects: List[UserProjectRecord]) -> List[UserProjectRecord]:
    conn = await get_database()
    with db_manager.lock():
        for p in projects:
            conn.execute(
                """
                INSERT INTO projects (
                    project_id, user_id, record_type, role_id, title, status,
                    data_json, created_at, updated_at
                ) VALUES (?, ?, 'recommended', ?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    role_id = excluded.role_id,
                    title = excluded.title,
                    status = excluded.status,
                    data_json = excluded.data_json,
                    updated_at = excluded.updated_at
                """,
                (
                    p.project_id,
                    user_id,
                    p.role_id,
                    p.title,
                    p.status,
                    json.dumps(p.model_dump()),
                    p.created_at,
                    p.updated_at,
                ),
            )
        conn.commit()
    return projects


async def get_user_projects(user_id: str) -> List[UserProjectRecord]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            """
            SELECT data_json FROM projects
            WHERE user_id = ? AND record_type = 'recommended'
            ORDER BY created_at DESC LIMIT 50
            """,
            (user_id,),
        ).fetchall()
    return [UserProjectRecord.model_validate(json.loads(r["data_json"])) for r in rows]


async def get_user_project_by_id(user_id: str, project_id: str) -> Optional[UserProjectRecord]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            """
            SELECT data_json FROM projects
            WHERE user_id = ? AND project_id = ? AND record_type = 'recommended'
            """,
            (user_id, project_id),
        ).fetchone()
    return UserProjectRecord.model_validate(json.loads(row["data_json"])) if row else None


async def update_user_project(project: UserProjectRecord) -> UserProjectRecord:
    conn = await get_database()
    project.updated_at = utc_now_iso()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO projects (
                project_id, user_id, record_type, role_id, title, status,
                data_json, created_at, updated_at
            ) VALUES (?, ?, 'recommended', ?, ?, ?, ?, ?, ?)
            ON CONFLICT(project_id) DO UPDATE SET
                status = excluded.status,
                data_json = excluded.data_json,
                updated_at = excluded.updated_at
            """,
            (
                project.project_id,
                project.user_id,
                project.role_id,
                project.title,
                project.status,
                json.dumps(project.model_dump()),
                project.created_at,
                project.updated_at,
            ),
        )
        conn.commit()
    return project


async def save_portfolio_evaluation(result: ProjectEvaluationResult) -> None:
    conn = await get_database()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO projects (
                project_id, user_id, record_type, role_id, title, status,
                data_json, created_at, updated_at
            ) VALUES (?, ?, 'github_evaluation', ?, ?, ?, ?, ?, ?)
            ON CONFLICT(project_id) DO UPDATE SET
                data_json = excluded.data_json,
                updated_at = excluded.updated_at
            """,
            (
                result.project_id,
                result.user_id,
                result.target_role_id,
                result.repo_name,
                "evaluated" if result.added_to_portfolio else "preview",
                json.dumps(result.model_dump()),
                result.evaluated_at,
                result.evaluated_at,
            ),
        )
        conn.commit()


async def get_portfolio_evaluations(user_id: str) -> List[ProjectEvaluationResult]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            """
            SELECT data_json FROM projects
            WHERE user_id = ? AND record_type = 'github_evaluation' AND status = 'evaluated'
            ORDER BY created_at DESC LIMIT 30
            """,
            (user_id,),
        ).fetchall()
    return [ProjectEvaluationResult.model_validate(json.loads(r["data_json"])) for r in rows]


# ---------------------------------------------------------------------------
# Progress Table
# ---------------------------------------------------------------------------

async def log_progress_event(
    user_id: str,
    event_type: str,
    reason: str,
    previous_readiness: float,
    new_readiness: float,
    hours_logged: float = 0.0,
    skills_affected: Optional[List[str]] = None,
) -> ProgressEvent:
    conn = await get_database()
    now_dt = datetime.now(timezone.utc)
    event = ProgressEvent(
        event_id=new_id("prog"),
        user_id=user_id,
        event_type=event_type,  # type: ignore[arg-type]
        reason=reason,
        previous_readiness=round(previous_readiness, 1),
        new_readiness=round(new_readiness, 1),
        delta=round(new_readiness - previous_readiness, 1),
        hours_logged=round(hours_logged, 1),
        skills_affected=skills_affected or [],
        activity_date=now_dt.date().isoformat(),
        timestamp=now_dt.isoformat(),
    )
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO progress (
                event_id, user_id, event_type, reason,
                previous_readiness, new_readiness, delta,
                hours_logged, activity_date, skills_json, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.event_id,
                user_id,
                event.event_type,
                event.reason,
                event.previous_readiness,
                event.new_readiness,
                event.delta,
                event.hours_logged,
                event.activity_date,
                json.dumps(event.skills_affected),
                event.timestamp,
            ),
        )
        conn.commit()
    return event


async def get_progress_events(user_id: str, limit: int = 30) -> List[ProgressEvent]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            "SELECT * FROM progress WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [
        ProgressEvent(
            event_id=r["event_id"],
            user_id=r["user_id"],
            event_type=r["event_type"],
            reason=r["reason"],
            previous_readiness=r["previous_readiness"],
            new_readiness=r["new_readiness"],
            delta=r["delta"],
            hours_logged=r["hours_logged"],
            skills_affected=json.loads(r["skills_json"]),
            activity_date=r["activity_date"],
            timestamp=r["timestamp"],
        )
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Combined Resume & GitHub Profile Analyses Table
# ---------------------------------------------------------------------------

async def save_profile_analysis(
    record: CombinedProfileAnalysisResponse,
) -> CombinedProfileAnalysisResponse:
    conn = await get_database()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO profile_analyses (
                id, user_id, github_username, resume_filename,
                professional_summary, analysis_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                github_username = excluded.github_username,
                resume_filename = excluded.resume_filename,
                professional_summary = excluded.professional_summary,
                analysis_json = excluded.analysis_json
            """,
            (
                record.id,
                record.user_id,
                record.github_username,
                record.resume_filename,
                record.analysis.professional_summary,
                json.dumps(record.model_dump()),
                record.created_at,
            ),
        )
        conn.commit()
    return record


async def get_user_profile_analyses(
    user_id: str, limit: int = 10
) -> List[ProfileAnalysisListItem]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            """
            SELECT id, user_id, github_username, resume_filename, professional_summary, created_at
            FROM profile_analyses
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [
        ProfileAnalysisListItem(
            id=r["id"],
            user_id=r["user_id"],
            github_username=r["github_username"],
            resume_filename=r["resume_filename"],
            professional_summary=r["professional_summary"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


async def get_profile_analysis_by_id(
    user_id: str, analysis_id: str
) -> Optional[CombinedProfileAnalysisResponse]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT analysis_json FROM profile_analyses WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchone()
    return (
        CombinedProfileAnalysisResponse.model_validate(json.loads(row["analysis_json"]))
        if row
        else None
    )


async def get_latest_profile_analysis(
    user_id: str,
) -> Optional[CombinedProfileAnalysisResponse]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            """
            SELECT analysis_json FROM profile_analyses
            WHERE user_id = ?
            ORDER BY created_at DESC LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    return (
        CombinedProfileAnalysisResponse.model_validate(json.loads(row["analysis_json"]))
        if row
        else None
    )


# ---------------------------------------------------------------------------
# Mandatory Onboarding, Resumes, GitHub Profiles & Master Profiles
# ---------------------------------------------------------------------------

async def upsert_user_onboarding(user_id: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    conn = await get_database()
    now = utc_now_iso()
    existing = await get_user_onboarding(user_id)
    merged = {**(existing or {}), **fields, "user_id": user_id, "updated_at": now}
    onb_id = (existing or {}).get("id") or new_id("onb")
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO user_onboarding (
                id, user_id, education, college, degree, graduation_year,
                career_interest, career_domain, preferred_roles_json, experience_level,
                weekly_learning_hours, career_goals, preferred_learning_style,
                onboarding_completed, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                education = excluded.education,
                college = excluded.college,
                degree = excluded.degree,
                graduation_year = excluded.graduation_year,
                career_interest = excluded.career_interest,
                career_domain = excluded.career_domain,
                preferred_roles_json = excluded.preferred_roles_json,
                experience_level = excluded.experience_level,
                weekly_learning_hours = excluded.weekly_learning_hours,
                career_goals = excluded.career_goals,
                preferred_learning_style = excluded.preferred_learning_style,
                onboarding_completed = excluded.onboarding_completed,
                updated_at = excluded.updated_at
            """,
            (
                onb_id,
                user_id,
                merged.get("education", ""),
                merged.get("college", ""),
                merged.get("degree", ""),
                merged.get("graduation_year"),
                merged.get("career_interest", ""),
                merged.get("career_domain", ""),
                json.dumps(merged.get("preferred_roles", [])),
                merged.get("experience_level", "Beginner"),
                int(merged.get("weekly_learning_hours", 10) or 10),
                merged.get("career_goals", ""),
                merged.get("preferred_learning_style", "Hands-on Projects"),
                int(bool(merged.get("onboarding_completed", False))),
                now,
            ),
        )
        conn.commit()
    return await get_user_onboarding(user_id)  # type: ignore[return-value]


async def get_user_onboarding(user_id: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT * FROM user_onboarding WHERE user_id = ?", (user_id,)
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "education": row["education"] or "",
        "college": row["college"] or "",
        "degree": row["degree"] or "",
        "graduation_year": row["graduation_year"],
        "career_interest": row["career_interest"] or "",
        "career_domain": row["career_domain"] or "",
        "preferred_roles": json.loads(row["preferred_roles_json"] or "[]"),
        "experience_level": row["experience_level"] or "Beginner",
        "weekly_learning_hours": row["weekly_learning_hours"] or 10,
        "career_goals": row["career_goals"] or "",
        "preferred_learning_style": row["preferred_learning_style"] or "Hands-on Projects",
        "onboarding_completed": bool(row["onboarding_completed"]),
        "updated_at": row["updated_at"],
    }


async def save_user_resume_record(
    user_id: str,
    original_filename: str,
    stored_file_path: str,
    extracted_text: str,
) -> Dict[str, Any]:
    conn = await get_database()
    res_id = new_id("res")
    now = utc_now_iso()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO user_resumes (id, user_id, original_filename, stored_file_path, extracted_text, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (res_id, user_id, original_filename, stored_file_path, extracted_text, now),
        )
        conn.commit()
    return {
        "id": res_id,
        "user_id": user_id,
        "original_filename": original_filename,
        "stored_file_path": stored_file_path,
        "extracted_text": extracted_text,
        "uploaded_at": now,
    }


async def get_latest_user_resume(user_id: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT * FROM user_resumes WHERE user_id = ? ORDER BY uploaded_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    return dict(row)


async def save_github_profile_record(
    user_id: str,
    github_username: str,
    github_url: str,
    profile_data: Dict[str, Any],
    repositories_data: List[Dict[str, Any]],
) -> Dict[str, Any]:
    conn = await get_database()
    gh_id = new_id("ghp")
    now = utc_now_iso()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO github_profiles (
                id, user_id, github_username, github_url, profile_data, repositories_data, analyzed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                gh_id,
                user_id,
                github_username,
                github_url,
                json.dumps(profile_data),
                json.dumps(repositories_data),
                now,
            ),
        )
        conn.commit()
    return {
        "id": gh_id,
        "user_id": user_id,
        "github_username": github_username,
        "github_url": github_url,
        "profile_data": profile_data,
        "repositories_data": repositories_data,
        "analyzed_at": now,
    }


async def get_latest_github_profile(user_id: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT * FROM github_profiles WHERE user_id = ? ORDER BY analyzed_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "github_username": row["github_username"],
        "github_url": row["github_url"],
        "profile_data": json.loads(row["profile_data"]),
        "repositories_data": json.loads(row["repositories_data"]),
        "analyzed_at": row["analyzed_at"],
    }


async def save_master_profile(profile: MasterUserProfile) -> MasterUserProfile:
    conn = await get_database()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO master_profiles (id, user_id, profile_json, profile_version, generated_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                profile_json = excluded.profile_json,
                profile_version = excluded.profile_version,
                updated_at = excluded.updated_at
            """,
            (
                profile.id,
                profile.user_id,
                json.dumps(profile.model_dump()),
                profile.profile_version,
                profile.generated_at,
                profile.updated_at,
            ),
        )
        conn.commit()
    return profile


async def get_master_profile(user_id: str) -> Optional[MasterUserProfile]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT * FROM master_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
    if row is None:
        return None
    data = json.loads(row["profile_json"])
    data.setdefault("id", row["id"])
    data.setdefault("user_id", row["user_id"])
    data.setdefault("profile_version", row["profile_version"])
    return MasterUserProfile.model_validate(data)


# ---------------------------------------------------------------------------
# Assessments Table
# ---------------------------------------------------------------------------

async def save_assessment(assessment_doc: Dict[str, Any]) -> None:
    conn = await get_database()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO assessments (id, user_id, target_role_id, assessment_data, created_at, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                assessment_data = excluded.assessment_data,
                submitted_at = excluded.submitted_at
            """,
            (
                assessment_doc["assessment_id"],
                assessment_doc["user_id"],
                assessment_doc["target_role_id"],
                json.dumps(assessment_doc),
                assessment_doc["created_at"],
                assessment_doc.get("submitted_at"),
            ),
        )
        conn.commit()


async def get_assessment(assessment_id: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT assessment_data FROM assessments WHERE id = ?", (assessment_id,)
        ).fetchone()
    return json.loads(row["assessment_data"]) if row else None


async def get_user_assessments(user_id: str, limit: int = 20) -> List[AssessmentHistoryItem]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            "SELECT assessment_data FROM assessments WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    out: List[AssessmentHistoryItem] = []
    for r in rows:
        d = json.loads(r["assessment_data"])
        out.append(
            AssessmentHistoryItem(
                assessment_id=d["assessment_id"],
                target_role_id=d["target_role_id"],
                target_role_name=d.get("target_role_name", d["target_role_id"]),
                skills_tested=d.get("skills_tested", []),
                overall_score=d.get("overall_score"),
                total_questions=len(d.get("questions", [])),
                submitted=bool(d.get("submitted", False)),
                created_at=d["created_at"],
                submitted_at=d.get("submitted_at"),
            )
        )
    return out


# ---------------------------------------------------------------------------
# User Progress Summary & Career Chatbot Messages
# ---------------------------------------------------------------------------

async def upsert_user_progress_snapshot(user_id: str, progress_data: Dict[str, Any]) -> None:
    conn = await get_database()
    now = utc_now_iso()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO user_progress (id, user_id, progress_data, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                progress_data = excluded.progress_data,
                updated_at = excluded.updated_at
            """,
            (new_id("uprog"), user_id, json.dumps(progress_data), now),
        )
        conn.commit()


async def get_user_progress_snapshot(user_id: str) -> Optional[Dict[str, Any]]:
    conn = await get_database()
    with db_manager.lock():
        row = conn.execute(
            "SELECT progress_data FROM user_progress WHERE user_id = ?", (user_id,)
        ).fetchone()
    return json.loads(row["progress_data"]) if row else None


async def append_chat_message(user_id: str, msg: ChatMessageItem) -> ChatMessageItem:
    conn = await get_database()
    with db_manager.lock():
        conn.execute(
            """
            INSERT INTO chat_messages (id, user_id, role, content, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                msg.id,
                user_id,
                msg.role,
                msg.content,
                json.dumps(
                    {
                        "referenced_profile_facts": msg.referenced_profile_facts,
                        "suggested_followups": msg.suggested_followups,
                    }
                ),
                msg.created_at,
            ),
        )
        conn.commit()
    return msg


async def get_chat_history(user_id: str, limit: int = 30) -> List[ChatMessageItem]:
    conn = await get_database()
    with db_manager.lock():
        rows = conn.execute(
            "SELECT * FROM (SELECT * FROM chat_messages WHERE user_id = ? ORDER BY created_at DESC LIMIT ?) ORDER BY created_at ASC",
            (user_id, limit),
        ).fetchall()
    items: List[ChatMessageItem] = []
    for r in rows:
        meta = json.loads(r["metadata_json"] or "{}")
        items.append(
            ChatMessageItem(
                id=r["id"],
                role=r["role"],
                content=r["content"],
                referenced_profile_facts=meta.get("referenced_profile_facts", []),
                suggested_followups=meta.get("suggested_followups", []),
                created_at=r["created_at"],
            )
        )
    return items
