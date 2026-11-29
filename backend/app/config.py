from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"

# Explicitly load backend/.env via python-dotenv
load_dotenv(BACKEND_DIR / ".env", override=False)


class Settings(BaseSettings):
    APP_NAME: str = "SkillLens"
    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # JWT Security
    JWT_SECRET_KEY: str = "skilllens-dev-secret-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 10080  # 7 days

    # Google Gemini API
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash"

    # SQLite (DB Browser for SQLite compatible)
    SQLITE_DB_PATH: str = "skilllens.db"

    # GitHub & Uploads & Rate Limiting
    GITHUB_TOKEN: str = ""
    MAX_RESUME_SIZE_MB: int = 5
    RATE_LIMIT_PER_MINUTE: int = 120

    model_config = SettingsConfigDict(
        env_file=[str(BACKEND_DIR / ".env"), str(PROJECT_ROOT / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def roles_data_path(self) -> Path:
        return DATA_DIR / "career_roles.json"

    @property
    def sqlite_db_path(self) -> Path:
        p = Path(self.SQLITE_DB_PATH)
        if not p.is_absolute():
            return BACKEND_DIR / p
        return p

    @property
    def max_resume_bytes(self) -> int:
        return self.MAX_RESUME_SIZE_MB * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    load_dotenv(BACKEND_DIR / ".env", override=False)
    return Settings()
