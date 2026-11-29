"""Career Intelligence, Evidence-Based Skill Gap Analysis, and What-If Simulator routes."""

from fastapi import APIRouter, Depends, HTTPException

from app.database import repository as repo
from app.schemas.models import (
    CareerRecommendResponse,
    SimulatorRequest,
    SimulatorResponse,
    SkillAnalyzeRequest,
    SkillGapReport,
    utc_now_iso,
)
from app.services import career_engine, career_matcher, skill_analyzer
from app.services.personalization_service import build_personalized_context
from app.utils.auth import require_completed_onboarding

router = APIRouter(tags=["Career & Skills Intelligence"])


# ---------------------------------------------------------------------------
# Career Routes (/api/v1/career/*)
# ---------------------------------------------------------------------------

@router.get("/career/roles")
async def list_career_roles():
    roles = await repo.get_all_roles()
    return {"count": len(roles), "roles": roles}


@router.post("/career/recommend", response_model=CareerRecommendResponse)
async def recommend_careers(user_id: str = Depends(require_completed_onboarding)):
    ctx = await build_personalized_context(user_id, feature_type="career_recommendation")
    profile = ctx["student_profile"]
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    skills = ctx["skills"]
    roles = await repo.get_all_roles()

    recs, ai_mode, ai_note = await career_matcher.generate_career_recommendations(
        profile,
        skills,
        roles,
        personalized_context_json=ctx["prompt_context_json"],
    )
    resp = CareerRecommendResponse(
        user_id=user_id,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        recommendations=recs,
    )
    await repo.save_recommendations(user_id, resp)
    return resp


@router.get("/career/recommendations", response_model=CareerRecommendResponse)
async def get_saved_recommendations(user_id: str = Depends(require_completed_onboarding)):
    saved = await repo.get_recommendations(user_id)
    if saved is not None:
        return saved
    return await recommend_careers(user_id=user_id)


# ---------------------------------------------------------------------------
# Skill Gap Analyzer (/api/v1/skills/*)
# ---------------------------------------------------------------------------

@router.post("/skills/analyze", response_model=SkillGapReport)
async def analyze_skills(
    payload: SkillAnalyzeRequest = SkillAnalyzeRequest(),
    user_id: str = Depends(require_completed_onboarding),
):
    ctx = await build_personalized_context(user_id, feature_type="skill_gap")
    profile = ctx["student_profile"]
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")

    role_id = payload.role_id or profile.target_role_id or "data-analyst"
    role = await repo.get_role_by_id(role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Career role '{role_id}' not found.")

    if profile.target_role_id != role.role_id:
        profile.target_role_id = role.role_id
        await repo.save_student_profile(user_id, profile)

    skills = ctx["skills"]
    report = await skill_analyzer.analyze_skill_gaps(user_id, skills, role)
    await repo.save_skill_gap_report(report)
    return report


# ---------------------------------------------------------------------------
# What-If Career Simulator (/api/v1/simulator)
# ---------------------------------------------------------------------------

@router.post("/simulator", response_model=SimulatorResponse)
async def run_simulator(
    payload: SimulatorRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    profile = await repo.get_student_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    role = await repo.get_role_by_id(payload.role_id)
    if role is None:
        raise HTTPException(status_code=404, detail=f"Career role '{payload.role_id}' not found.")

    skills = await repo.get_user_skills(user_id)
    sim_res = career_engine.run_what_if_simulation(
        profile=profile,
        skills=skills,
        role=role,
        simulated_inputs=payload.simulated_skills,
    )
    return SimulatorResponse(
        user_id=user_id,
        role_id=role.role_id,
        role_name=role.role_name,
        **sim_res,
    )
