"""Student onboarding, profile management, resume upload, and GitHub profile analysis routes."""

import json
import logging
from typing import Dict, List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel

from app.database import repository as repo
from app.prompts import templates
from app.schemas.models import (
    CombinedProfileAnalysisResponse,
    ExtractedSkillFromAI,
    GithubAnalyzeRequest,
    GithubAnalyzeResponse,
    GithubSkillRepoLink,
    ProfileAnalysisListItem,
    ProfileResponse,
    ResumeAnalyzeResponse,
    ResumeExtractionAI,
    SkillEvidenceItem,
    StudentProfile,
    StudentProjectEntry,
    UserProfileUpdate,
)
from app.services import career_matcher, fallback_engine
from app.services.gemini_service import gemini_service
from app.services.github_service import GitHubServiceError, fetch_public_github_profile
from app.services.profile_analyzer import (
    analyze_student_profile,
    build_profile_analysis_pdf,
    run_combined_profile_analysis,
)
from app.services.resume_parser import ResumeParseError, extract_text_from_resume
from app.utils.auth import get_current_user_id
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name

logger = logging.getLogger("skilllens.routes.profile")

router = APIRouter(prefix="/profile", tags=["Student Profile & Integrations"])


class GithubSynthesisAI(BaseModel):
    demonstrated_technologies: List[str]
    resume_connections: List[str]
    skill_repo_links: List[GithubSkillRepoLink] = []
    skills: List[ExtractedSkillFromAI]


@router.get("", response_model=ProfileResponse)
async def get_profile(
    include_analysis: bool = False,
    user_id: str = Depends(get_current_user_id),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")
    analysis = None
    if include_analysis:
        skills = await repo.get_user_skills(user_id)
        analysis, _, _ = await analyze_student_profile(profile, skills)
    return ProfileResponse(profile=profile, analysis=analysis)


@router.put("", response_model=ProfileResponse)
async def update_profile(
    payload: UserProfileUpdate,
    user_id: str = Depends(get_current_user_id),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    update_data = payload.model_dump(exclude_unset=True)
    updated_profile = StudentProfile.model_validate({**profile.model_dump(), **update_data})

    # Keep target_role_id aligned if preferred_roles was supplied
    if payload.preferred_roles and not payload.target_role_id:
        roles = await repo.get_all_roles()
        by_name = {r.role_name.lower(): r.role_id for r in roles}
        by_id = {r.role_id.lower(): r.role_id for r in roles}
        first_pref = payload.preferred_roles[0].strip().lower()
        if first_pref in by_id:
            updated_profile.target_role_id = by_id[first_pref]
        elif first_pref in by_name:
            updated_profile.target_role_id = by_name[first_pref]

    saved_profile = await repo.save_student_profile(user_id, updated_profile)
    updated_skills = await repo.sync_self_reported_skills(user_id, saved_profile)

    # Log onboarding/profile update progress milestone
    role = (
        await repo.get_role_by_id(saved_profile.target_role_id)
        if saved_profile.target_role_id
        else None
    )
    readiness = career_matcher.calculate_role_readiness(updated_skills, role) if role else 0.0
    await repo.log_progress_event(
        user_id=user_id,
        event_type="profile",
        reason="Updated student profile & onboarding preferences",
        previous_readiness=readiness,
        new_readiness=readiness,
        skills_affected=[s.name for s in updated_skills[:5]],
    )

    analysis, _, _ = await analyze_student_profile(saved_profile, updated_skills)
    return ProfileResponse(profile=saved_profile, analysis=analysis)


@router.post("/resume", response_model=ResumeAnalyzeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    apply_to_profile: bool = Form(default=False),
    user_id: str = Depends(get_current_user_id),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    content = await file.read()
    filename = file.filename or "resume.pdf"
    try:
        extracted_text, char_count = extract_text_from_resume(filename, content)
    except ResumeParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ai_mode = "demo_fallback"
    ai_note = None
    if not gemini_service.is_configured():
        extraction = fallback_engine.fallback_resume_extraction(extracted_text)
        ai_note = "GEMINI_API_KEY not configured: using deterministic resume extractor."
    else:
        try:
            prompt = templates.resume_extraction_prompt(extracted_text)
            extraction = await gemini_service.generate_structured(
                prompt, ResumeExtractionAI, timeout_sec=24.0
            )
            ai_mode = "gemini"
        except Exception as exc:
            logger.warning("Resume extraction Gemini fallback (%s)", exc)
            extraction = fallback_engine.fallback_resume_extraction(extracted_text)
            ai_note = f"Gemini unavailable ({type(exc).__name__}); using deterministic extractor."

    before_skills = await repo.get_user_skills(user_id)
    updated_skills = before_skills

    if apply_to_profile:
        by_norm = {s.normalized_name: s for s in before_skills}
        for sk in extraction.skills:
            canon = normalize_skill_name(sk.name)
            if not canon:
                continue
            norm = canon.lower()
            ev = SkillEvidenceItem(
                source="Resume evidence",
                description=sk.evidence_description,
                strength=sk.evidence_strength,
                confidence_contribution=52 if sk.evidence_strength != "strong" else 60,
            )
            merged = merge_skill_record(by_norm.get(norm), canon, ev, proficiency_hint=sk.proficiency_estimate)
            merged.claimed_proficiency = merged.claimed_proficiency or sk.proficiency_estimate
            merged.verified_evidence_score = max(merged.verified_evidence_score or 0.0, 52.0)
            by_norm[norm] = merged

        updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
        # Merge extracted projects & languages if missing
        merged_langs = list(dict.fromkeys([*profile.programming_languages, *extraction.programming_languages]))
        merged_tools = list(dict.fromkeys([*profile.tools, *extraction.frameworks_and_tools]))
        existing_proj_titles = {p.title.lower() for p in profile.projects}
        new_projs = list(profile.projects)
        for ep in extraction.projects:
            if ep.name.lower() not in existing_proj_titles:
                new_projs.append(
                    StudentProjectEntry(
                        title=ep.name,
                        description=ep.description,
                        technologies=ep.technologies,
                    )
                )
        profile.programming_languages = merged_langs
        profile.tools = merged_tools
        profile.projects = new_projs
        profile.resume_filename = filename
        profile.resume_extracted_text_preview = extracted_text[:600]
        await repo.save_student_profile(user_id, profile)

        role = await repo.get_role_by_id(profile.target_role_id) if profile.target_role_id else None
        prev_r = career_matcher.calculate_role_readiness(before_skills, role) if role else 0.0
        new_r = career_matcher.calculate_role_readiness(updated_skills, role) if role else 0.0
        await repo.log_progress_event(
            user_id=user_id,
            event_type="resume",
            reason=f"Confirmed extracted resume evidence from '{filename}'",
            previous_readiness=prev_r,
            new_readiness=new_r,
            skills_affected=[s.name for s in extraction.skills[:6]],
        )

    return ResumeAnalyzeResponse(
        user_id=user_id,
        filename=filename,
        char_count=char_count,
        applied_to_profile=apply_to_profile,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        extraction=extraction,
        skills_updated=updated_skills,
    )


@router.post("/github", response_model=GithubAnalyzeResponse)
async def analyze_github_profile(
    payload: GithubAnalyzeRequest,
    user_id: str = Depends(get_current_user_id),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    before_skills = await repo.get_user_skills(user_id)

    try:
        gh_data = await fetch_public_github_profile(payload.github_url)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to contact GitHub API: {exc}",
        ) from exc

    repos_dicts = [r.model_dump() for r in gh_data["repos"]]
    existing_names = [s.name for s in before_skills]

    def _fallback_synthesis() -> GithubSynthesisAI:
        techs: List[str] = []
        skill_repos: Dict[str, List[str]] = {}
        skills_out: List[ExtractedSkillFromAI] = []
        connections: List[str] = []
        existing_lower = {s.lower() for s in existing_names}

        for r in repos_dicts:
            langs = r.get("languages_used") or ([r["language"]] if r.get("language") else [])
            for lang in langs:
                canon = normalize_skill_name(lang)
                if not canon:
                    continue
                if canon not in techs:
                    techs.append(canon)
                skill_repos.setdefault(canon, []).append(r["name"])
                strength = "strong" if r.get("has_readme") and r.get("stars", 0) > 0 else "moderate"
                skills_out.append(
                    ExtractedSkillFromAI(
                        name=canon,
                        category="GitHub Repository",
                        proficiency_estimate=3.2 if strength == "strong" else 2.7,
                        evidence_description=f"Used in public repository '{r['name']}' ({r.get('description') or 'no description'}).",
                        evidence_strength=strength,
                    )
                )
                if canon.lower() in existing_lower:
                    connections.append(f"Public repo '{r['name']}' provides code evidence for '{canon}'.")

        links = [
            GithubSkillRepoLink(
                skill=sk,
                supporting_repos=list(dict.fromkeys(rlist)),
                evidence_note=f"Detected across {len(set(rlist))} public repository(ies).",
            )
            for sk, rlist in skill_repos.items()
        ]
        return GithubSynthesisAI(
            demonstrated_technologies=techs,
            resume_connections=list(dict.fromkeys(connections))[:6],
            skill_repo_links=links,
            skills=skills_out,
        )

    ai_mode = "demo_fallback"
    ai_note = None
    if not gemini_service.is_configured():
        synthesis = _fallback_synthesis()
        ai_note = "GEMINI_API_KEY not configured: using deterministic GitHub metadata synthesis."
    else:
        try:
            prompt = templates.github_synthesis_prompt(
                gh_data["username"], json.dumps(repos_dicts, indent=2), existing_names
            )
            synthesis = await gemini_service.generate_structured(
                prompt, GithubSynthesisAI, timeout_sec=22.0
            )
            ai_mode = "gemini"
        except Exception as exc:
            logger.warning("GitHub synthesis Gemini fallback (%s)", exc)
            synthesis = _fallback_synthesis()
            ai_note = f"Gemini unavailable ({type(exc).__name__}); using deterministic GitHub synthesis."

    by_norm = {s.normalized_name: s for s in before_skills}
    for sk in synthesis.skills:
        canon = normalize_skill_name(sk.name)
        if not canon:
            continue
        norm = canon.lower()
        ev = SkillEvidenceItem(
            source="Project evidence",
            description=sk.evidence_description,
            strength=sk.evidence_strength,
            confidence_contribution=72,
        )
        merged = merge_skill_record(by_norm.get(norm), canon, ev, proficiency_hint=sk.proficiency_estimate)
        merged.project_evidence_score = max(merged.project_evidence_score or 0.0, 72.0)
        merged.verified_evidence_score = max(merged.verified_evidence_score or 0.0, 68.0)
        by_norm[norm] = merged

    updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
    profile.github_url = gh_data["profile_url"]
    await repo.save_student_profile(user_id, profile)

    role = await repo.get_role_by_id(profile.target_role_id) if profile.target_role_id else None
    prev_r = career_matcher.calculate_role_readiness(before_skills, role) if role else 0.0
    new_r = career_matcher.calculate_role_readiness(updated_skills, role) if role else 0.0
    await repo.log_progress_event(
        user_id=user_id,
        event_type="github",
        reason=f"Inspected public GitHub profile '@{gh_data['username']}' ({len(gh_data['repos'])} repos)",
        previous_readiness=prev_r,
        new_readiness=new_r,
        skills_affected=synthesis.demonstrated_technologies[:6],
    )

    return GithubAnalyzeResponse(
        user_id=user_id,
        github_username=gh_data["username"],
        profile_url=gh_data["profile_url"],
        public_repos_count=gh_data["public_repos_count"],
        followers=gh_data["followers"],
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        repos_analyzed=gh_data["repos"],
        demonstrated_technologies=synthesis.demonstrated_technologies,
        skill_repo_links=synthesis.skill_repo_links,
        resume_connections=synthesis.resume_connections,
        skills_updated=updated_skills,
    )


@router.post("/analyze", response_model=CombinedProfileAnalysisResponse)
async def analyze_combined_profile(
    resume: UploadFile = File(...),
    github_url: str = Form(...),
    apply_to_profile: bool = Form(default=True),
    user_id: str = Depends(get_current_user_id),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found.")

    content = await resume.read()
    filename = resume.filename or "resume.pdf"
    try:
        return await run_combined_profile_analysis(
            user_id=user_id,
            resume_filename=filename,
            resume_bytes=content,
            github_url=github_url,
            apply_to_profile=apply_to_profile,
        )
    except ResumeParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GitHubServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Combined profile analysis failed for user=%s (%s)", user_id, type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to complete profile analysis: {exc}",
        ) from exc


@router.get("/analyses", response_model=List[ProfileAnalysisListItem])
async def list_profile_analyses(user_id: str = Depends(get_current_user_id)):
    return await repo.get_user_profile_analyses(user_id, limit=15)


@router.get("/analyses/{analysis_id}", response_model=CombinedProfileAnalysisResponse)
async def get_profile_analysis_detail(
    analysis_id: str,
    user_id: str = Depends(get_current_user_id),
):
    record = await repo.get_profile_analysis_by_id(user_id, analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Profile analysis not found.")
    return record


@router.get("/analyses/{analysis_id}/pdf")
async def download_profile_analysis_pdf(
    analysis_id: str,
    user_id: str = Depends(get_current_user_id),
):
    record = await repo.get_profile_analysis_by_id(user_id, analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Profile analysis not found.")
    pdf_bytes = build_profile_analysis_pdf(record)
    safe_user = record.github_username.replace("/", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="SkillLens_Profile_Report_{safe_user}.pdf"'
        },
    )
