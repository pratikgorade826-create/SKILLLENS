"""Combine all v1 API routers under /api/v1."""

from typing import Any, Dict
from fastapi import APIRouter

from app.database import db_manager
from app.routes import (
    assessment,
    auth,
    career_skills,
    chat,
    onboarding,
    profile,
    projects,
    roadmap_progress,
)
from app.services.gemini_service import gemini_service

api_v1_router = APIRouter(prefix="/api/v1")


@api_v1_router.get("/health", tags=["Health"])
async def health_check() -> Dict[str, Any]:
    db_status = await db_manager.status()
    return {
        "status": "ok",
        "app": "SkillLens",
        "version": "1.0.0",
        "database": db_status,
        "gemini_configured": gemini_service.is_configured(),
    }


api_v1_router.include_router(auth.router)
api_v1_router.include_router(onboarding.router)
api_v1_router.include_router(profile.router)
api_v1_router.include_router(assessment.router)
api_v1_router.include_router(career_skills.router)
api_v1_router.include_router(roadmap_progress.router)
api_v1_router.include_router(projects.router)
api_v1_router.include_router(chat.router)
