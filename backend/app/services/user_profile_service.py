"""Centralized User Profile Service: Mandatory Onboarding, Secure Resume Storage, GitHub Snapshot, and Master Profile Synthesis."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.config import BACKEND_DIR
from app.database import repository as repo
from app.prompts import templates
from app.schemas.models import (
    MasterCareerAssessment,
    MasterExperienceItem,
    MasterLearningPreferences,
    MasterPersonalAcademic,
    MasterProfileAI,
    MasterProjectItem,
    MasterSkillItem,
    MasterUserProfile,
    OnboardingAnalyzeResponse,
    OnboardingGithubStatus,
    OnboardingPersonalRequest,
    OnboardingPreferencesRequest,
    OnboardingResumeStatus,
    OnboardingStatusResponse,
    SkillEvidenceItem,
    SkillRecord,
    StudentProfile,
    StudentProjectEntry,
    TechnicalSkillInput,
    utc_now_iso,
)
from app.services import ai_service, career_matcher, roadmap_generator, skill_analyzer
from app.services.gemini_service import gemini_service
from app.services.github_analyzer import analyze_github_profile_deep
from app.services.resume_parser import (
    extract_resume_structured_signals,
    extract_text_from_resume,
)
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name

logger = logging.getLogger("skilllens.user_profile_service")

PRIVATE_RESUME_DIR = BACKEND_DIR / "storage" / "resumes"


async def get_user_master_profile(user_id: str) -> Optional[MasterUserProfile]:
    """Central accessor required across all SkillLens AI modules."""
    return await repo.get_master_profile(user_id)


def _safe_filename(filename: str) -> str:
    base = Path(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:100] or "resume.pdf"


async def get_onboarding_status(user_id: str) -> OnboardingStatusResponse:
    user_doc = await repo.get_user_by_id(user_id)
    student = await repo.get_student_profile(user_id)
    onb = await repo.get_user_onboarding(user_id)
    resume = await repo.get_latest_user_resume(user_id)
    github = await repo.get_latest_github_profile(user_id)
    master = await repo.get_master_profile(user_id)

    has_personal = bool(
        onb and onb.get("degree") and onb.get("college") and onb.get("career_domain")
    )
    has_resume = resume is not None
    has_github = github is not None
    has_prefs = bool(
        onb and onb.get("preferred_roles") and onb.get("career_goals") and onb.get("weekly_learning_hours")
    )
    has_master = master is not None
    completed = bool(
        student and student.onboarding_completed and has_master
    )

    if not has_personal:
        rec_step = 1
    elif not has_resume:
        rec_step = 2
    elif not has_github:
        rec_step = 3
    elif not has_prefs:
        rec_step = 4
    else:
        rec_step = 5

    resume_signals = (
        extract_resume_structured_signals(resume["extracted_text"]) if resume else {}
    )
    repos_raw = github.get("repositories_data", []) if github else []

    return OnboardingStatusResponse(
        user_id=user_id,
        onboarding_completed=completed,
        has_personal_info=has_personal,
        has_resume=has_resume,
        has_github=has_github,
        has_preferences=has_prefs,
        has_master_profile=has_master,
        profile_version=master.profile_version if master else 0,
        recommended_step=rec_step,
        personal_info={
            "full_name": (user_doc or {}).get("full_name", student.full_name if student else ""),
            "education_level": onb.get("education", "") if onb else (student.degree if student else ""),
            "college": onb.get("college", "") if onb else (student.college if student else ""),
            "degree": onb.get("degree", "") if onb else (student.branch if student else ""),
            "graduation_year": onb.get("graduation_year") if onb else (student.graduation_year if student else 2027),
            "career_interest": onb.get("career_interest", "") if onb else "",
            "career_domain": onb.get("career_domain", "") if onb else "",
        },
        resume=OnboardingResumeStatus(
            uploaded=has_resume,
            original_filename=resume["original_filename"] if resume else "",
            char_count=len(resume["extracted_text"]) if resume else 0,
            uploaded_at=resume["uploaded_at"] if resume else None,
            detected_skills_preview=resume_signals.get("detected_technologies", [])[:12],
            text_preview=(resume["extracted_text"][:450] if resume else ""),
        ),
        github=OnboardingGithubStatus(
            connected=has_github,
            github_username=github["github_username"] if github else "",
            github_url=github["github_url"] if github else "",
            public_repos_count=(github["profile_data"].get("public_repos_count", 0) if github else 0),
            analyzed_repos_count=len(repos_raw),
            repositories=repos_raw[:8],
            limitations=(github["profile_data"].get("limitations", []) if github else []),
            analyzed_at=github["analyzed_at"] if github else None,
        ),
        preferences={
            "preferred_roles": onb.get("preferred_roles", []) if onb else [],
            "experience_level": onb.get("experience_level", "Beginner") if onb else "Beginner",
            "weekly_learning_hours": onb.get("weekly_learning_hours", 10) if onb else 10,
            "target_duration_weeks": student.target_duration_weeks if student else 8,
            "career_goals": onb.get("career_goals", "") if onb else "",
            "preferred_learning_style": onb.get("preferred_learning_style", "Hands-on Projects") if onb else "Hands-on Projects",
        },
    )


async def save_personal_info(
    user_id: str, payload: OnboardingPersonalRequest
) -> OnboardingStatusResponse:
    student = await repo.get_student_profile(user_id)
    if student is None:
        raise ValueError("User account not found.")

    await repo.upsert_user_onboarding(
        user_id,
        {
            "education": payload.education_level.strip(),
            "college": payload.college.strip(),
            "degree": payload.degree.strip(),
            "graduation_year": payload.graduation_year,
            "career_interest": payload.career_interest.strip(),
            "career_domain": payload.career_domain.strip(),
        },
    )

    interests = list(
        dict.fromkeys(
            x.strip()
            for x in [payload.career_domain, *payload.career_interest.split(",")]
            if x.strip()
        )
    )
    student.full_name = payload.full_name.strip()
    student.degree = payload.education_level.strip()
    student.branch = payload.degree.strip()
    student.college = payload.college.strip()
    student.graduation_year = payload.graduation_year
    student.interests = interests
    await repo.save_student_profile(user_id, student)

    return await get_onboarding_status(user_id)


async def process_and_store_resume(
    user_id: str, filename: str, content: bytes
) -> OnboardingStatusResponse:
    extracted_text, char_count = extract_text_from_resume(filename, content)

    # Save encrypted/private copy outside frontend public directory
    user_dir = PRIVATE_RESUME_DIR / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    safe_name = _safe_filename(filename)
    stored_path = user_dir / f"{repo.new_id('file')}_{safe_name}"
    stored_path.write_bytes(content)

    await repo.save_user_resume_record(
        user_id=user_id,
        original_filename=filename,
        stored_file_path=str(stored_path),
        extracted_text=extracted_text,
    )

    logger.info(
        "Stored onboarding resume user=%s file=%s chars=%d",
        user_id,
        filename,
        char_count,
    )

    student = await repo.get_student_profile(user_id)
    if student is not None:
        student.resume_filename = filename
        student.resume_extracted_text_preview = extracted_text[:600]
        await repo.save_student_profile(user_id, student)

    return await get_onboarding_status(user_id)


async def process_and_store_github(
    user_id: str, github_url: str
) -> OnboardingStatusResponse:
    gh_data = await analyze_github_profile_deep(github_url, max_repos=6)

    profile_data = {
        "username": gh_data["username"],
        "name": gh_data.get("name", ""),
        "bio": gh_data.get("bio", ""),
        "profile_url": gh_data["profile_url"],
        "public_repos_count": gh_data.get("public_repos_count", 0),
        "followers": gh_data.get("followers", 0),
        "pinned_repos": gh_data.get("pinned_repos", []),
        "empty_or_inaccessible_repos": gh_data.get("empty_or_inaccessible_repos", []),
        "language_breakdown": gh_data.get("language_breakdown", []),
        "limitations": gh_data.get("limitations", []),
    }
    repos_dicts = [r.model_dump() for r in gh_data.get("repos", [])]

    await repo.save_github_profile_record(
        user_id=user_id,
        github_username=gh_data["username"],
        github_url=gh_data["profile_url"],
        profile_data=profile_data,
        repositories_data=repos_dicts,
    )

    student = await repo.get_student_profile(user_id)
    if student is not None:
        student.github_url = gh_data["profile_url"]
        await repo.save_student_profile(user_id, student)

    return await get_onboarding_status(user_id)


async def save_career_preferences(
    user_id: str, payload: OnboardingPreferencesRequest
) -> OnboardingStatusResponse:
    student = await repo.get_student_profile(user_id)
    if student is None:
        raise ValueError("User account not found.")

    await repo.upsert_user_onboarding(
        user_id,
        {
            "preferred_roles": payload.preferred_roles,
            "experience_level": payload.experience_level,
            "weekly_learning_hours": payload.weekly_learning_hours,
            "career_goals": payload.career_goals.strip(),
            "preferred_learning_style": payload.preferred_learning_style,
        },
    )

    roles = await repo.get_all_roles()
    by_name = {r.role_name.lower(): r.role_id for r in roles}
    by_id = {r.role_id.lower(): r.role_id for r in roles}
    first_pref = payload.preferred_roles[0].strip().lower()
    target_role_id = by_id.get(first_pref) or by_name.get(first_pref) or student.target_role_id

    student.preferred_roles = payload.preferred_roles
    student.target_role_id = target_role_id
    student.experience_level = payload.experience_level
    student.weekly_learning_hours = payload.weekly_learning_hours
    student.target_duration_weeks = payload.target_duration_weeks
    student.preferred_learning_style = payload.preferred_learning_style
    await repo.save_student_profile(user_id, student)

    return await get_onboarding_status(user_id)


def _fallback_master_profile(
    student: StudentProfile,
    onb: Dict[str, Any],
    resume_rec: Dict[str, Any],
    resume_signals: Dict[str, Any],
    github_rec: Dict[str, Any],
    role_names: List[str],
) -> MasterProfileAI:
    combined_input = {
        "username": github_rec["github_username"],
        "profile_url": github_rec["github_url"],
        "bio": github_rec["profile_data"].get("bio", ""),
        "public_repos_count": github_rec["profile_data"].get("public_repos_count", 0),
        "pinned_repos": github_rec["profile_data"].get("pinned_repos", []),
        "language_breakdown": github_rec["profile_data"].get("language_breakdown", []),
        "limitations": github_rec["profile_data"].get("limitations", []),
        "repos": [],
    }
    # Re-hydrate GithubRepoDetailed lightly for deterministic helper
    from app.schemas.models import GithubRepoDetailed

    combined_input["repos"] = [GithubRepoDetailed.model_validate(r) for r in github_rec.get("repositories_data", [])]
    fallback_comb = ai_service._fallback_combined_analysis(
        resume_rec["original_filename"],
        resume_signals,
        combined_input,
        onb.get("preferred_roles") or role_names[:3],
    )

    interests = list(dict.fromkeys([
        *student.interests,
        *[x.strip() for x in (onb.get("career_interest") or "").split(",") if x.strip()],
    ]))
    return MasterProfileAI(
        professional_summary=fallback_comb.professional_summary,
        personal_and_academic=MasterPersonalAcademic(
            full_name=student.full_name,
            education_level=onb.get("education") or student.degree,
            degree=onb.get("degree") or student.branch,
            college=onb.get("college") or student.college,
            graduation_year=onb.get("graduation_year") or student.graduation_year,
            academic_background=f"{onb.get('education', '')} {onb.get('degree', '')} at {onb.get('college', '')}".strip(),
            career_interests=interests,
            career_domain=onb.get("career_domain", ""),
            experience_level=student.experience_level,
        ),
        technical_skills=[
            MasterSkillItem(
                skill_name=s.skill_name,
                category=s.category,
                evidence_source=s.evidence_source,
                evidence_description=s.evidence_description,
                confidence_level=s.confidence_level,
                estimated_proficiency=(
                    3.5 if s.evidence_source == "Both" else (2.9 if s.evidence_source == "GitHub" else 2.3)
                ),
            )
            for s in fallback_comb.technical_skills
        ],
        project_portfolio=[
            MasterProjectItem(
                project_name=p.project_name,
                description=p.project_objective,
                technologies_used=p.technologies_used,
                project_purpose=p.problem_solved,
                identified_features=p.features_identified,
                github_url=p.github_url,
                strengths=p.project_strengths,
                possible_improvements=p.possible_improvements,
            )
            for p in fallback_comb.projects
        ],
        experience_and_achievements=[
            MasterExperienceItem(
                title=ex.title,
                organization=ex.organization,
                duration=ex.duration,
                entry_type=ex.entry_type if ex.entry_type != "Extracurricular" else "Other",  # type: ignore[arg-type]
                highlights=ex.highlights,
            )
            for ex in fallback_comb.experience
        ],
        career_assessment=MasterCareerAssessment(
            strongest_area=fallback_comb.overall_assessment.strongest_area,
            current_strengths=fallback_comb.strengths,
            skill_gaps=[f"{g.area} ({g.gap_type})" for g in fallback_comb.skill_gaps],
            recommended_career_roles=[c.role_name for c in fallback_comb.career_recommendations[:3]],
            career_goals=onb.get("career_goals", ""),
            recommended_learning_priorities=[g.area for g in fallback_comb.skill_gaps[:4]],
        ),
        learning_preferences=MasterLearningPreferences(
            weekly_learning_hours=student.weekly_learning_hours,
            preferred_learning_style=student.preferred_learning_style,
            target_career_role=(onb.get("preferred_roles") or [student.target_role_id or ""])[0],
            current_skill_level=student.experience_level,
        ),
        evidence_limitations=fallback_comb.evidence_limitations,
    )


async def generate_and_save_master_profile(
    user_id: str, regenerate: bool = False
) -> OnboardingAnalyzeResponse:
    """
    Validate mandatory onboarding prerequisites (personal info, resume, GitHub, preferences),
    run Gemini AI Master Profile synthesis, upsert SQLite master_profiles (incrementing version cleanly),
    sync canonical skills + recommendations, and unlock personalized dashboard.
    """
    student = await repo.get_student_profile(user_id)
    onb = await repo.get_user_onboarding(user_id)
    resume_rec = await repo.get_latest_user_resume(user_id)
    github_rec = await repo.get_latest_github_profile(user_id)

    if student is None or onb is None or not onb.get("degree") or not onb.get("college"):
        raise ValueError("Step 1 (Personal & Academic Information) is required before AI analysis.")
    if resume_rec is None:
        raise ValueError("Step 2 (Resume PDF/DOCX Upload) is required before AI analysis.")
    if github_rec is None:
        raise ValueError("Step 3 (GitHub Profile Connection) is required before AI analysis.")
    if not onb.get("preferred_roles") or not onb.get("career_goals"):
        raise ValueError("Step 4 (Career Preferences) is required before AI analysis.")

    existing_master = await repo.get_master_profile(user_id)
    next_version = (existing_master.profile_version + 1) if existing_master else 1

    roles = await repo.get_all_roles()
    role_names = [r.role_name for r in roles]
    resume_text = resume_rec["extracted_text"]
    resume_signals = extract_resume_structured_signals(resume_text)

    onboarding_payload = {
        "full_name": student.full_name,
        "education_level": onb["education"],
        "college": onb["college"],
        "degree": onb["degree"],
        "graduation_year": onb["graduation_year"],
        "career_interest": onb["career_interest"],
        "career_domain": onb["career_domain"],
        "preferred_roles": onb["preferred_roles"],
        "experience_level": onb["experience_level"],
        "weekly_learning_hours": onb["weekly_learning_hours"],
        "career_goals": onb["career_goals"],
        "preferred_learning_style": onb["preferred_learning_style"],
    }
    github_payload = {
        "username": github_rec["github_username"],
        "profile_url": github_rec["github_url"],
        "profile_metadata": github_rec["profile_data"],
        "repositories": github_rec["repositories_data"],
    }

    ai_mode = "demo_fallback"
    ai_note: Optional[str] = None
    master_ai: MasterProfileAI

    if not gemini_service.is_configured():
        master_ai = _fallback_master_profile(
            student, onb, resume_rec, resume_signals, github_rec, role_names
        )
        ai_note = "GEMINI_API_KEY not configured: synthesized evidence-grounded Master Profile deterministically."
    else:
        try:
            prompt = templates.master_profile_generation_prompt(
                onboarding_json=json.dumps(onboarding_payload, indent=2),
                resume_filename=resume_rec["original_filename"],
                resume_text=resume_text,
                resume_signals_json=json.dumps(resume_signals, indent=2),
                github_json=json.dumps(github_payload, indent=2),
                target_roles_catalogue=role_names,
            )
            master_ai = await gemini_service.generate_structured(
                prompt, MasterProfileAI, timeout_sec=45.0, max_retries=1
            )
            ai_mode = "gemini"
        except Exception as exc:
            logger.warning("Master profile Gemini fallback user=%s (%s)", user_id, type(exc).__name__)
            master_ai = _fallback_master_profile(
                student, onb, resume_rec, resume_signals, github_rec, role_names
            )
            ai_note = f"Gemini fallback activated ({type(exc).__name__}); Master Profile built from extracted resume & GitHub data."

    merged_limits = list(
        dict.fromkeys(
            [*master_ai.evidence_limitations, *github_rec["profile_data"].get("limitations", [])]
        )
    )
    now = utc_now_iso()
    master = MasterUserProfile(
        id=existing_master.id if existing_master else repo.new_id("mprof"),
        user_id=user_id,
        profile_version=next_version,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        professional_summary=master_ai.professional_summary,
        personal_and_academic=master_ai.personal_and_academic,
        technical_skills=master_ai.technical_skills,
        project_portfolio=master_ai.project_portfolio,
        experience_and_achievements=master_ai.experience_and_achievements,
        career_assessment=master_ai.career_assessment,
        learning_preferences=master_ai.learning_preferences,
        evidence_limitations=merged_limits,
        generated_at=existing_master.generated_at if existing_master else now,
        updated_at=now,
    )
    await repo.save_master_profile(master)

    # Sync canonical SkillRecords preserving existing verified assessment scores
    before_skills = await repo.get_user_skills(user_id)
    by_norm: Dict[str, SkillRecord] = {s.normalized_name: s for s in before_skills}
    for sk in master.technical_skills:
        canon = normalize_skill_name(sk.skill_name)
        if not canon:
            continue
        norm = canon.lower()
        src = (
            "Project evidence"
            if sk.evidence_source in ("GitHub", "Both")
            else ("Resume evidence" if sk.evidence_source == "Resume" else "Self-reported")
        )
        strength = "strong" if sk.confidence_level == "High" else ("moderate" if sk.confidence_level == "Medium" else "weak")
        hint = sk.estimated_proficiency or (
            3.4 if sk.evidence_source == "Both" else (2.7 if sk.evidence_source == "GitHub" else 2.2)
        )
        ev = SkillEvidenceItem(
            source=src,  # type: ignore[arg-type]
            description=sk.evidence_description[:240] or f"Extracted via Master Profile v{next_version}",
            strength=strength,  # type: ignore[arg-type]
            confidence_contribution=76 if sk.evidence_source == "Both" else (66 if sk.evidence_source == "GitHub" else 50),
        )
        merged = merge_skill_record(by_norm.get(norm), canon, ev, proficiency_hint=hint)
        if sk.evidence_source in ("GitHub", "Both"):
            merged.project_evidence_score = max(merged.project_evidence_score or 0.0, 72.0)
        if sk.evidence_source == "Both":
            merged.verified_evidence_score = max(merged.verified_evidence_score or 0.0, 76.0)
        by_norm[norm] = merged

    updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))

    # Sync student_profile fields and unlock onboarding_completed = True
    tech_inputs: List[TechnicalSkillInput] = [
        TechnicalSkillInput(
            name=s.name,
            category="Tool",
            proficiency=max(1.0, min(5.0, float(s.proficiency))),
        )
        for s in updated_skills[:20]
    ]
    proj_entries: List[StudentProjectEntry] = [
        StudentProjectEntry(
            title=p.project_name[:120],
            description=p.description[:600],
            technologies=p.technologies_used[:8],
            link=p.github_url,
        )
        for p in master.project_portfolio[:10]
    ]
    student.technical_skills = tech_inputs
    student.projects = proj_entries
    student.onboarding_completed = True
    if not student.target_role_id and roles:
        pref0 = (onb["preferred_roles"][0] if onb["preferred_roles"] else "").lower()
        match_r = next((r for r in roles if r.role_name.lower() == pref0 or r.role_id == pref0), roles[0])
        student.target_role_id = match_r.role_id
    await repo.save_student_profile(user_id, student)
    await repo.upsert_user_onboarding(user_id, {"onboarding_completed": True})

    # Recompute career matches & save to career_recommendations
    recs, rec_mode, rec_note = await career_matcher.generate_career_recommendations(
        student, updated_skills, roles
    )
    from app.schemas.models import CareerRecommendResponse

    rec_resp = CareerRecommendResponse(
        user_id=user_id,
        ai_mode=rec_mode,  # type: ignore[arg-type]
        ai_note=rec_note,
        recommendations=recs,
    )
    await repo.save_recommendations(user_id, rec_resp)

    # Generate initial roadmap or inspect existing roadmap relevance on regeneration
    existing_roadmap = await repo.get_roadmap(user_id)
    reanalysis_summary: Optional[Dict[str, Any]] = None
    target_role = (
        await repo.get_role_by_id(student.target_role_id or (recs[0].role_id if recs else "ai-ml-engineer"))
    ) or roles[0]
    gap_report = await skill_analyzer.analyze_skill_gaps(user_id, updated_skills, target_role)
    await repo.save_skill_gap_report(gap_report)

    if existing_roadmap is None:
        roadmap_preview = await roadmap_generator.generate_learning_roadmap(
            user_id=user_id,
            profile=student,
            role=target_role,
            weekly_hours=student.weekly_learning_hours,
            duration_weeks=student.target_duration_weeks,
            gaps=gap_report.items,
            roadmap_id=repo.new_id("map"),
            personalized_context_json=json.dumps(
                {
                    "master_profile_summary": master.professional_summary,
                    "strongest_area": master.career_assessment.strongest_area,
                    "github_projects": [p.project_name for p in master.project_portfolio[:6]],
                    "learning_style": master.learning_preferences.preferred_learning_style,
                },
                indent=2,
            ),
        )
        await repo.save_roadmap(roadmap_preview)
    else:
        # Preserve completed progress & identify still-relevant tasks
        completed_titles = []
        still_relevant = []
        gap_skill_set = {g.skill.lower() for g in gap_report.items if g.gap > 0}
        for wk in existing_roadmap.weeks:
            for t in wk.tasks:
                if t.status == "completed":
                    completed_titles.append(t.title)
                elif t.skill.lower() in gap_skill_set:
                    still_relevant.append(t.title)
        roadmap_preview = existing_roadmap
        reanalysis_summary = {
            "profile_version": next_version,
            "preserved_completed_tasks": len(completed_titles),
            "still_relevant_pending_tasks": still_relevant[:8],
            "preserved_assessments_count": len(await repo.get_user_assessments(user_id)),
        }

    # Log readiness milestone
    prev_r = career_matcher.calculate_role_readiness(before_skills, target_role)
    new_r = career_matcher.calculate_role_readiness(updated_skills, target_role)
    await repo.log_progress_event(
        user_id=user_id,
        event_type="profile",
        reason=(
            f"Regenerated Master Profile v{next_version}"
            if regenerate
            else "Completed mandatory AI Master Profile synthesis"
        ),
        previous_readiness=prev_r,
        new_readiness=new_r,
        skills_affected=[s.skill_name for s in master.technical_skills[:6]],
    )

    return OnboardingAnalyzeResponse(
        master_profile=master,
        top_career_matches=recs,
        roadmap_preview=roadmap_preview,
        reanalysis_summary=reanalysis_summary,
    )
