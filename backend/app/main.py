"""FastAPI application entrypoint for SkillLens."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import db_manager
from app.routes import api_v1_router, profile as profile_routes
from app.services.gemini_service import gemini_service
from app.utils.rate_limit import RateLimitMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db_manager.connect()
    yield
    await db_manager.close()


settings = get_settings()
app = FastAPI(
    title="SkillLens API",
    description="AI-Powered Career Intelligence & Development Platform (FastAPI + Gemini + SQLite)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(RateLimitMiddleware, max_requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router)
# Explicit /api/profile/* alias alongside /api/v1/profile/*
app.include_router(profile_routes.router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "SkillLens",
        "tagline": "Know Your Skills. Discover Your Career. Build Your Future.",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


@app.get("/api/health")
async def legacy_health_alias():
    db_status = await db_manager.status()
    return {
        "status": "ok",
        "app": "SkillLens",
        "database": db_status,
        "gemini_configured": gemini_service.is_configured(),
    }
