"""SQLite database manager compatible with DB Browser for SQLite."""

import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import get_settings

logger = logging.getLogger("skilllens.db")

REQUIRED_TABLES = [
    "users",
    "skills",
    "career_recommendations",
    "roadmaps",
    "projects",
    "progress",
    "career_roles",
    "skill_gap_reports",
    "profile_analyses",
    "user_onboarding",
    "user_resumes",
    "github_profiles",
    "master_profiles",
    "assessments",
    "user_progress",
    "chat_messages",
]

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = DELETE;

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    degree TEXT DEFAULT '',
    branch TEXT DEFAULT '',
    college TEXT DEFAULT '',
    target_role_id TEXT,
    weekly_learning_hours INTEGER DEFAULT 10,
    experience_level TEXT DEFAULT 'Beginner',
    onboarding_completed INTEGER DEFAULT 0,
    profile_completion_pct INTEGER DEFAULT 0,
    profile_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    name TEXT NOT NULL,
    proficiency REAL NOT NULL,
    confidence INTEGER NOT NULL,
    verification_status TEXT NOT NULL,
    assessment_score REAL,
    record_json TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(user_id, normalized_name),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS career_recommendations (
    user_id TEXT PRIMARY KEY,
    top_role_name TEXT,
    top_compatibility_score REAL,
    data_json TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS skill_gap_reports (
    user_id TEXT NOT NULL,
    role_id TEXT NOT NULL,
    role_name TEXT NOT NULL,
    readiness_score REAL NOT NULL,
    data_json TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS roadmaps (
    roadmap_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    role_id TEXT NOT NULL,
    role_name TEXT NOT NULL,
    weekly_hours INTEGER NOT NULL,
    duration_weeks INTEGER NOT NULL,
    data_json TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    record_type TEXT NOT NULL,
    role_id TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT,
    data_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS progress (
    event_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    previous_readiness REAL NOT NULL,
    new_readiness REAL NOT NULL,
    delta REAL NOT NULL,
    hours_logged REAL NOT NULL DEFAULT 0,
    activity_date TEXT NOT NULL,
    skills_json TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS career_roles (
    role_id TEXT PRIMARY KEY,
    role_name TEXT NOT NULL,
    category TEXT NOT NULL,
    role_description TEXT NOT NULL,
    data_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile_analyses (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    github_username TEXT NOT NULL,
    resume_filename TEXT NOT NULL,
    professional_summary TEXT NOT NULL,
    analysis_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_onboarding (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    education TEXT DEFAULT '',
    college TEXT DEFAULT '',
    degree TEXT DEFAULT '',
    graduation_year INTEGER,
    career_interest TEXT DEFAULT '',
    career_domain TEXT DEFAULT '',
    preferred_roles_json TEXT NOT NULL DEFAULT '[]',
    experience_level TEXT DEFAULT 'Beginner',
    weekly_learning_hours INTEGER DEFAULT 10,
    career_goals TEXT DEFAULT '',
    preferred_learning_style TEXT DEFAULT 'Hands-on Projects',
    onboarding_completed INTEGER DEFAULT 0,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_resumes (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_file_path TEXT NOT NULL,
    extracted_text TEXT NOT NULL,
    uploaded_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS github_profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    github_username TEXT NOT NULL,
    github_url TEXT NOT NULL,
    profile_data TEXT NOT NULL,
    repositories_data TEXT NOT NULL,
    analyzed_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS master_profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    profile_json TEXT NOT NULL,
    profile_version INTEGER NOT NULL DEFAULT 1,
    generated_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessments (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    target_role_id TEXT NOT NULL,
    assessment_data TEXT NOT NULL,
    created_at TEXT NOT NULL,
    submitted_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_progress (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    progress_data TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_skills_user ON skills(user_id);
CREATE INDEX IF NOT EXISTS idx_projects_user ON projects(user_id);
CREATE INDEX IF NOT EXISTS idx_progress_user ON progress(user_id);
CREATE INDEX IF NOT EXISTS idx_profile_analyses_user ON profile_analyses(user_id);
CREATE INDEX IF NOT EXISTS idx_resumes_user ON user_resumes(user_id);
CREATE INDEX IF NOT EXISTS idx_github_user ON github_profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_assessments_user ON assessments(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_user ON chat_messages(user_id);
"""


class SQLiteDatabaseManager:
    def __init__(self) -> None:
        self._conn: Optional[sqlite3.Connection] = None
        self._db_path: Optional[Path] = None
        self._lock = threading.RLock()

    async def connect(self) -> sqlite3.Connection:
        with self._lock:
            settings = get_settings()
            target_path = settings.sqlite_db_path
            if self._conn is not None and self._db_path == target_path:
                return self._conn

            if self._conn is not None:
                try:
                    self._conn.close()
                except Exception:
                    pass

            target_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(target_path), check_same_thread=False, timeout=15.0)
            conn.row_factory = sqlite3.Row
            conn.executescript(SCHEMA_SQL)
            conn.commit()

            self._conn = conn
            self._db_path = target_path
            self._seed_career_roles(conn)
            self._migrate_existing_onboarded_users(conn)
            logger.info("Connected to SQLite database (%s)", target_path)
            return self._conn

    def _migrate_existing_onboarded_users(self, conn: sqlite3.Connection) -> None:
        """Safely create baseline master_profiles for legacy already-onboarded users without deleting data."""
        import uuid

        rows = conn.execute(
            """
            SELECT u.user_id, u.full_name, u.email, u.degree, u.branch, u.college,
                   u.target_role_id, u.weekly_learning_hours, u.experience_level, u.profile_json
            FROM users u
            WHERE u.onboarding_completed = 1
              AND NOT EXISTS (SELECT 1 FROM master_profiles m WHERE m.user_id = u.user_id)
            """
        ).fetchall()
        if not rows:
            return

        now = datetime.now(timezone.utc).isoformat()
        for r in rows:
            prof_raw = json.loads(r["profile_json"])
            skills_rows = conn.execute(
                "SELECT record_json FROM skills WHERE user_id = ?", (r["user_id"],)
            ).fetchall()
            skills_list = [json.loads(sr["record_json"]) for sr in skills_rows]

            conn.execute(
                """
                INSERT OR IGNORE INTO user_onboarding (
                    id, user_id, education, college, degree, graduation_year,
                    career_interest, career_domain, preferred_roles_json, experience_level,
                    weekly_learning_hours, career_goals, preferred_learning_style,
                    onboarding_completed, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    f"onb-{uuid.uuid4().hex[:10]}",
                    r["user_id"],
                    r["degree"] or "",
                    r["college"] or "",
                    f"{r['degree']} {r['branch']}".strip(),
                    prof_raw.get("graduation_year"),
                    ", ".join(prof_raw.get("interests") or []),
                    ", ".join(prof_raw.get("interests") or []),
                    json.dumps(prof_raw.get("preferred_roles") or []),
                    r["experience_level"] or "Beginner",
                    r["weekly_learning_hours"] or 10,
                    ", ".join(prof_raw.get("preferred_roles") or []),
                    prof_raw.get("preferred_learning_style") or "Hands-on Projects",
                    now,
                ),
            )

            master_payload = {
                "user_id": r["user_id"],
                "profile_version": 1,
                "personal_and_academic": {
                    "full_name": r["full_name"],
                    "education_level": r["degree"] or "",
                    "degree": f"{r['degree']} {r['branch']}".strip(),
                    "college": r["college"] or "",
                    "graduation_year": prof_raw.get("graduation_year"),
                    "academic_background": f"{r['degree']} in {r['branch']} at {r['college']}".strip(" at"),
                    "career_interests": prof_raw.get("interests") or [],
                    "career_domain": ", ".join(prof_raw.get("interests") or []),
                    "experience_level": r["experience_level"] or "Beginner",
                },
                "professional_summary": (
                    f"{r['full_name']} is an {r['experience_level'] or 'Beginner'}-level learner targeting "
                    f"{', '.join(prof_raw.get('preferred_roles') or [r['target_role_id'] or 'technology roles'])}."
                ),
                "technical_skills": [
                    {
                        "skill_name": s.get("name", ""),
                        "category": "Other Technical Skills",
                        "evidence_source": "Resume" if "Resume evidence" in s.get("evidence_sources", []) else "Self-reported",
                        "evidence_description": "Migrated from existing profile skills.",
                        "confidence_level": "Medium" if s.get("confidence", 0) >= 50 else "Limited Evidence",
                        "estimated_proficiency": s.get("proficiency"),
                    }
                    for s in skills_list
                ],
                "project_portfolio": [
                    {
                        "project_name": p.get("title", "Project"),
                        "description": p.get("description", ""),
                        "technologies_used": p.get("technologies", []),
                        "project_purpose": p.get("description", ""),
                        "identified_features": [],
                        "github_url": p.get("link"),
                        "strengths": [],
                        "possible_improvements": [],
                    }
                    for p in (prof_raw.get("projects") or [])
                ],
                "experience_and_achievements": [],
                "career_assessment": {
                    "strongest_area": skills_list[0].get("name", "Core Foundations") if skills_list else "Foundations",
                    "current_strengths": [s.get("name", "") for s in skills_list[:5]],
                    "skill_gaps": [],
                    "recommended_career_roles": prof_raw.get("preferred_roles") or [],
                    "career_goals": ", ".join(prof_raw.get("preferred_roles") or []),
                    "recommended_learning_priorities": [s.get("name", "") for s in skills_list[:3]],
                },
                "learning_preferences": {
                    "weekly_learning_hours": r["weekly_learning_hours"] or 10,
                    "preferred_learning_style": prof_raw.get("preferred_learning_style") or "Hands-on Projects",
                    "target_career_role": r["target_role_id"] or "",
                    "current_skill_level": r["experience_level"] or "Beginner",
                },
                "evidence_limitations": ["Migrated from prior SkillLens onboarding profile; regenerate via Settings to include latest Resume & GitHub analysis."],
                "generated_at": now,
                "updated_at": now,
            }
            conn.execute(
                """
                INSERT OR IGNORE INTO master_profiles (id, user_id, profile_json, profile_version, generated_at, updated_at)
                VALUES (?, ?, ?, 1, ?, ?)
                """,
                (f"mprof-{uuid.uuid4().hex[:10]}", r["user_id"], json.dumps(master_payload), now, now),
            )
        conn.commit()

    def _seed_career_roles(self, conn: sqlite3.Connection) -> None:
        settings = get_settings()
        roles_path = settings.roles_data_path
        if not roles_path.exists():
            return

        with roles_path.open("r", encoding="utf-8") as f:
            roles = json.load(f)

        now = datetime.now(timezone.utc).isoformat()
        valid_ids = [r["role_id"] for r in roles]
        if valid_ids:
            placeholders = ",".join("?" for _ in valid_ids)
            conn.execute(
                f"DELETE FROM career_roles WHERE role_id NOT IN ({placeholders})",
                valid_ids,
            )

        for role in roles:
            conn.execute(
                """
                INSERT INTO career_roles (role_id, role_name, category, role_description, data_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(role_id) DO UPDATE SET
                    role_name = excluded.role_name,
                    category = excluded.category,
                    role_description = excluded.role_description,
                    data_json = excluded.data_json,
                    updated_at = excluded.updated_at
                """,
                (
                    role["role_id"],
                    role["role_name"],
                    role["category"],
                    role["role_description"],
                    json.dumps(role),
                    now,
                ),
            )
        conn.commit()

    async def get_conn(self) -> sqlite3.Connection:
        with self._lock:
            settings = get_settings()
            if self._conn is None or self._db_path != settings.sqlite_db_path:
                return await self.connect()
            return self._conn

    def lock(self) -> threading.RLock:
        return self._lock

    async def status(self) -> Dict[str, Any]:
        conn = await self.get_conn()
        with self._lock:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            tables: List[str] = [r["name"] for r in rows]
        return {
            "mode": "sqlite",
            "engine": "SQLite (DB Browser compatible)",
            "database_file": str(self._db_path) if self._db_path else "",
            "connected": True,
            "tables": tables,
        }

    async def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.commit()
                    self._conn.close()
                except Exception:
                    pass
            self._conn = None
            self._db_path = None


db_manager = SQLiteDatabaseManager()


async def get_database() -> sqlite3.Connection:
    return await db_manager.get_conn()
