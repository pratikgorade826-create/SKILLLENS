"""Project Recommender & GitHub Portfolio Evaluator routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.database import repository as repo
from app.schemas.models import (
    ProjectEvaluateRequest,
    ProjectEvaluationResult,
    ProjectRecommendRequest,
    ProjectStatusUpdateRequest,
    SkillEvidenceItem,
    UserProjectRecord,
)
from app.services import career_matcher, project_recommender, skill_analyzer
from app.services.github_service import GitHubServiceError, fetch_repo_for_evaluation
from app.services.personalization_service import build_personalized_context
from app.utils.auth import require_completed_onboarding
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name

router = APIRouter(prefix="/projects", tags=["Portfolio Projects"])


@router.get("")
async def list_projects(user_id: str = Depends(require_completed_onboarding)):
    recommended = await repo.get_user_projects(user_id)
    evaluated = await repo.get_portfolio_evaluations(user_id)
    return {
        "recommended_projects": recommended,
        "evaluated_repositories": evaluated,
    }


@router.post("/recommend")
async def recommend_projects(
    payload: ProjectRecommendRequest = ProjectRecommendRequest(),
    user_id: str = Depends(require_completed_onboarding),
):
    ctx = await build_personalized_context(user_id, feature_type="project_recommendation")
    profile = ctx["student_profile"]
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")

    role_id = payload.role_id or profile.target_role_id or "data-analyst"
    role = await repo.get_role_by_id(role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Career role '{role_id}' not found.")

    skills = ctx["skills"]
    gap_report = await repo.get_skill_gap_report(user_id, role.role_id)
    if gap_report is None:
        gap_report = await skill_analyzer.analyze_skill_gaps(user_id, skills, role, include_ai_explanation=False)
    gaps = gap_report.items if gap_report else []

    master = ctx["master_profile"]
    existing_titles = [p.project_name for p in master.project_portfolio] if master else []

    projects, free_resources, ai_mode, ai_note = await project_recommender.recommend_projects_for_user(
        user_id=user_id,
        profile=profile,
        role=role,
        gaps=gaps,
        new_id_fn=repo.new_id,
        difficulty_filter=payload.difficulty,
        existing_portfolio_titles=existing_titles,
    )

    # Preserve statuses for existing projects with the same title + role
    existing = await repo.get_user_projects(user_id)
    existing_by_key = {(p.role_id, p.title.lower()): p for p in existing}
    final_projects: list[UserProjectRecord] = []
    for proj in projects:
        prev = existing_by_key.get((proj.role_id, proj.title.lower()))
        if prev:
            final_projects.append(
                proj.model_copy(
                    update={
                        "project_id": prev.project_id,
                        "status": prev.status,
                        "github_repo_url": prev.github_repo_url,
                        "created_at": prev.created_at,
                    }
                )
            )
        else:
            final_projects.append(proj)

    await repo.save_user_projects(user_id, final_projects)
    return {
        "user_id": user_id,
        "role_id": role.role_id,
        "role_name": role.role_name,
        "ai_mode": ai_mode,
        "ai_note": ai_note,
        "projects": final_projects,
        "free_resources": free_resources,
    }


@router.put("/{project_id}/status", response_model=UserProjectRecord)
async def update_project_status(
    project_id: str,
    payload: ProjectStatusUpdateRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    proj = await repo.get_user_project_by_id(user_id, project_id)
    if proj is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    new_status = payload.status
    proj.status = new_status
    if payload.github_repo_url is not None:
        proj.github_repo_url = payload.github_repo_url
    saved = await repo.update_user_project(proj)

    if new_status == "completed":
        before_skills = await repo.get_user_skills(user_id)
        role = await repo.get_role_by_id(proj.role_id)
        prev_r = career_matcher.calculate_role_readiness(before_skills, role) if role else 0.0
        by_norm = {s.normalized_name: s for s in before_skills}
        for sk in proj.required_skills:
            canon = normalize_skill_name(sk)
            if not canon:
                continue
            norm = canon.lower()
            ev = SkillEvidenceItem(
                source="Project evidence",
                description=f"Completed portfolio project '{proj.title}'.",
                strength="strong" if proj.difficulty != "Beginner" else "moderate",
                confidence_contribution=75,
            )
            merged = merge_skill_record(by_norm.get(norm), canon, ev, proficiency_hint=3.1)
            merged.project_evidence_score = max(merged.project_evidence_score or 0.0, 75.0)
            by_norm[norm] = merged
        updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
        new_r = career_matcher.calculate_role_readiness(updated_skills, role) if role else 0.0
        await repo.log_progress_event(
            user_id=user_id,
            event_type="project",
            reason=f"Completed portfolio project '{proj.title}'",
            previous_readiness=prev_r,
            new_readiness=new_r,
            hours_logged=4.0,
            skills_affected=proj.required_skills[:5],
        )

    return saved


@router.post("/evaluate", response_model=ProjectEvaluationResult)
async def evaluate_github_repository(
    payload: ProjectEvaluateRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    role_id = payload.target_role_id or profile.target_role_id or "data-analyst"
    role = await repo.get_role_by_id(role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Career role '{role_id}' not found.")

    try:
        repo_data = await fetch_repo_for_evaluation(payload.repo_url)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch public repository metadata: {exc}",
        ) from exc

    eval_ai, ai_mode, ai_note = await project_recommender.evaluate_github_project(
        role.role_name, repo_data
    )
    scores = eval_ai.rubric_scores
    overall = round(
        scores.technical_implementation * 0.25
        + scores.code_organization * 0.20
        + scores.problem_solving * 0.20
        + scores.documentation * 0.15
        + scores.practical_relevance * 0.20,
        1,
    )

    result = ProjectEvaluationResult(
        project_id=repo.new_id("eval"),
        user_id=user_id,
        repo_url=repo_data["html_url"],
        repo_name=repo_data["full_name"],
        target_role_id=role.role_id,
        overall_score=overall,
        evaluation=eval_ai,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        added_to_portfolio=payload.add_to_portfolio,
    )

    if payload.add_to_portfolio:
        await repo.save_portfolio_evaluation(result)
        before_skills = await repo.get_user_skills(user_id)
        prev_r = career_matcher.calculate_role_readiness(before_skills, role)
        by_norm = {s.normalized_name: s for s in before_skills}
        for sk in eval_ai.skills_demonstrated:
            canon = normalize_skill_name(sk)
            if not canon:
                continue
            norm = canon.lower()
            ev = SkillEvidenceItem(
                source="Project evidence",
                description=f"Demonstrated in evaluated GitHub repo '{repo_data['full_name']}' ({overall}/100).",
                strength="strong" if overall >= 75 else "moderate",
                confidence_contribution=76,
            )
            merged = merge_skill_record(
                by_norm.get(norm),
                canon,
                ev,
                proficiency_hint=3.2 if overall >= 75 else 2.6,
            )
            merged.project_evidence_score = max(merged.project_evidence_score or 0.0, overall)
            merged.verified_evidence_score = max(merged.verified_evidence_score or 0.0, 72.0)
            by_norm[norm] = merged
        updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
        new_r = career_matcher.calculate_role_readiness(updated_skills, role)
        await repo.log_progress_event(
            user_id=user_id,
            event_type="project",
            reason=f"Evaluated GitHub repo '{repo_data['name']}' ({overall}/100)",
            previous_readiness=prev_r,
            new_readiness=new_r,
            skills_affected=eval_ai.skills_demonstrated[:5],
        )

    return result
