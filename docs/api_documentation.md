# SkillLens API Documentation (`/api/v1`)

Base URL (local): `http://127.0.0.1:8000/api/v1`  
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

All endpoints except `/health`, `/auth/register`, `/auth/login`, and `/career/roles` require a valid JWT Bearer token:
```
Authorization: Bearer <access_token>
```

## Authentication
- `POST /api/v1/auth/register` — Register a new user account (`full_name`, `email`, `password`) and receive JWT token.
- `POST /api/v1/auth/login` — Authenticate with email & password and receive JWT token.
- `GET /api/v1/auth/me` — Fetch the authenticated user's summary.

## Profile & External Integrations
- `GET /api/v1/profile` — Fetch full 6-step student profile and AI profile analysis.
- `PUT /api/v1/profile` — Update any onboarding step/profile fields and sync self-reported/project skills.
- `POST /api/v1/profile/resume` — Upload `.pdf` or `.docx` (`multipart/form-data`, `apply_to_profile` bool) for structured extraction and user confirmation.
- `POST /api/v1/profile/github` — Inspect a public GitHub profile/username and map repositories to skills.
- `POST /api/profile/analyze` (also `/api/v1/profile/analyze`) — Combined AI Resume + GitHub Profile Analyzer (`resume` `.pdf`/`.docx` + `github_url`) returning the 9-section structured profile intelligence report and persisting to `profile_analyses`.
- `GET /api/v1/profile/analyses` / `GET /api/v1/profile/analyses/{analysis_id}` / `GET /api/v1/profile/analyses/{analysis_id}/pdf` — List saved analyses, retrieve details, and download formatted PDF report.

## Career Intelligence & Skills
- `GET /api/v1/career/roles` — List the 10 curated career roles with required skills, educational foundations, and tiered projects.
- `POST /api/v1/career/recommend` — Compute top 3 career recommendations (`0.35*Skill + 0.25*Interest + 0.20*EduExp + 0.20*Preference`) and persist snapshot.
- `GET /api/v1/career/recommendations` — Retrieve saved recommendations (or compute if none exist).
- `POST /api/v1/skills/analyze` — Run Skill Gap Analyzer comparing current skills against required competencies (`Strong`, `Developing`, `Beginner`, `Not Assessed`).

## Roadmaps, Projects, Progress & Simulator
- `GET /api/v1/roadmap` — Fetch user's active roadmap.
- `POST /api/v1/roadmap/generate` — Generate a 4, 8, or 12-week roadmap respecting `weekly_hours`.
- `PUT /api/v1/roadmap/task/{task_id}` — Update task status (`pending`, `in_progress`, `completed`) and logged hours.
- `GET /api/v1/projects` — Fetch recommended projects and evaluated GitHub repositories.
- `POST /api/v1/projects/recommend` — Recommend practical portfolio projects aligned to career goals & skill gaps.
- `PUT /api/v1/projects/{project_id}/status` — Update project status (`recommended`, `in_progress`, `completed`).
- `POST /api/v1/projects/evaluate` — Statically evaluate a public GitHub repository against the 5-part engineering rubric.
- `GET /api/v1/progress` / `GET /api/v1/progress/analytics` — Retrieve completion %, hours, streak, score history, and skill improvement summary.
- `POST /api/v1/progress/analyze` — Run Gemini AI progress diagnosis and adapt pending roadmap tasks while preserving completed history.
- `POST /api/v1/progress/complete-task` — Mark a roadmap task complete and log hours.
- `GET /api/v1/dashboard` — Aggregate real backend records for the main dashboard.
- `POST /api/v1/simulator` — Run What-If readiness & compatibility projections.
