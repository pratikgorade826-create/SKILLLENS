"""Mandatory multi-step onboarding, Master Profile generation, and Settings reanalysis routes."""

import logging
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.schemas.models import (
    GithubAnalyzeRequest,
    MasterUserProfile,
    OnboardingAnalyzeResponse,
    OnboardingPersonalRequest,
    OnboardingPreferencesRequest,
    OnboardingStatusResponse,
)
from app.services import user_profile_service
from app.services.github_service import GitHubServiceError
from app.services.resume_parser import ResumeParseError
from app.utils.auth import get_current_user_id

logger = logging.getLogger("skilllens.routes.onboarding")

router = APIRouter(prefix="/onboarding", tags=["Mandatory Onboarding & Master Profile"])


@router.get("/status", response_model=OnboardingStatusResponse)
async def get_onboarding_status(user_id: str = Depends(get_current_user_id)):
    return await user_profile_service.get_onboarding_status(user_id)


@router.get("/master-profile", response_model=MasterUserProfile)
async def get_master_profile(user_id: str = Depends(get_current_user_id)):
    master = await user_profile_service.get_user_master_profile(user_id)
    if master is None:
        raise HTTPException(
            status_code=404,
            detail="Master Profile not yet generated. Complete onboarding steps first.",
        )
    return master


@router.post("/personal", response_model=OnboardingStatusResponse)
async def save_personal_step(
    payload: OnboardingPersonalRequest,
    user_id: str = Depends(get_current_user_id),
):
    try:
        return await user_profile_service.save_personal_info(user_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/resume", response_model=OnboardingStatusResponse)
async def upload_onboarding_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    content = await file.read()
    filename = file.filename or "resume.pdf"
    try:
        return await user_profile_service.process_and_store_resume(user_id, filename, content)
    except ResumeParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/github", response_model=OnboardingStatusResponse)
async def connect_onboarding_github(
    payload: GithubAnalyzeRequest,
    user_id: str = Depends(get_current_user_id),
):
    try:
        return await user_profile_service.process_and_store_github(user_id, payload.github_url)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.warning("Onboarding GitHub fetch failed user=%s (%s)", user_id, type(exc).__name__)
        raise HTTPException(status_code=502, detail=f"Failed to fetch GitHub profile: {exc}") from exc


@router.post("/preferences", response_model=OnboardingStatusResponse)
async def save_preferences_step(
    payload: OnboardingPreferencesRequest,
    user_id: str = Depends(get_current_user_id),
):
    try:
        return await user_profile_service.save_career_preferences(user_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/analyze", response_model=OnboardingAnalyzeResponse)
async def analyze_and_create_master_profile(
    regenerate: bool = Query(default=False),
    user_id: str = Depends(get_current_user_id),
):
    try:
        return await user_profile_service.generate_and_save_master_profile(
            user_id=user_id,
            regenerate=regenerate,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Master profile synthesis failed user=%s (%s)", user_id, type(exc).__name__)
        raise HTTPException(
            status_code=502,
            detail=f"AI Master Profile generation encountered an error: {exc}",
        ) from exc
