# SkillLens

> **Know Your Skills. Discover Your Career. Build Your Future.**

SkillLens is an AI-powered Career Intelligence & Development Platform built for engineering students, computer science undergraduates, fresh graduates, and beginners exploring technology careers.

- **Live Deployment (Netlify):** [https://deluxe-queijadas-50ac42.netlify.app](https://deluxe-queijadas-50ac42.netlify.app)

---

## Problem Statement

Students exploring tech careers commonly struggle with:
1. **Unstructured Self-Evaluation:** Listing technologies without mapping how current proficiencies stack up against target career requirements.
2. **Opaque Career Matching:** Generic advice that fails to explain *why* a career fits or separates interest fit from skill alignment.
3. **Static Roadmaps:** Fixed learning plans that ignore weekly study availability and never adapt as skill proficiencies grow.

---

## Solution Overview

SkillLens connects three core pillars:
1. **DISCOVER** — 6-step student onboarding + AI Career Intelligence across 10 curated technology roles.
2. **DEVELOP** — Skill gap diagnostics, portfolio project blueprints, and personalised 4/8/12-week roadmaps.
3. **PROGRESS** — Persistent task completion (`pending` / `in_progress` / `completed`), real learning hours and streak tracking, and adaptive learning adjustments that preserve completed history.

---

## Key Features

- **JWT Authentication & Ownership Isolation:** `bcrypt` password hashing, JWT bearer sessions, protected frontend routes, rate limiting, and per-user data isolation.
- **6-Step Student Onboarding Wizard:** Captures personal info, education, categorized technical skills with proficiency ratings, interests, experience/projects/internships, and career preferences.
- **Resume & GitHub Intelligence:** Extracts skills from PDF/DOCX resumes and public GitHub repositories into a canonical student skill profile.
- **AI Career Intelligence:** Ranks the top 3 career matches out of 10 curated roles using:
  `Match Score = (0.35 × Skill Alignment) + (0.25 × Interest Alignment) + (0.20 × Education/Experience Alignment) + (0.20 × Preference Alignment)`
  (explicitly labeled as a compatibility score, not a probability of employment).
- **Skill Gap Analyzer:** Compares your current skills against target career requirements (`Strong`, `Developing`, `Beginner`, `Not Assessed`) and recommends focused next steps.
- **Personalised 4/8/12-Week Roadmap Generator:** Weekly timeline with tasks, trusted resource URLs, exercises, and milestones tailored to weekly available hours.
- **Project Recommender & GitHub Evaluator:** Recommends beginner/intermediate/advanced portfolio projects aligned to skill gaps and statically evaluates public GitHub repositories.
- **Adaptive Learning Engine & Progress Analytics:** Tracks `(Completed Tasks / Total Tasks) × 100`, real active streaks, skill proficiency levels, and adapts future pending tasks while preserving completed history.

---

## Technology Stack

- **Frontend:** React, Vite, Tailwind CSS, React Router DOM, Axios, Recharts, Lucide React, React Hook Form, Zod
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLite (`sqlite3`), PyJWT, bcrypt
- **Database:** SQLite (`backend/skilllens.db`, directly inspectable in **DB Browser for SQLite**)
- **AI:** Google Gemini API (`google-genai` Python SDK) with structured JSON schemas, retries, and timeouts
- **Integrations:** GitHub REST API, PDF/DOCX Resume Extraction (`PyMuPDF`, `pypdf`, `python-docx`)

---

## Architecture & AI Services

All AI logic resides cleanly in `backend/app/services/`:
- `gemini_service.py` — Gemini structured JSON execution, retry/backoff, timeout, and trusted URL allowlist
- `profile_analyzer.py` — Student profile strengths & focus-area analysis
- `career_matcher.py` — Weighted compatibility & readiness scoring + Gemini explanations
- `skill_analyzer.py` — Skill coverage & skill gap diagnostics
- `roadmap_generator.py` — 4/8/12-week task & trusted-resource roadmap builder
- `project_recommender.py` — Gap-aligned project blueprints & GitHub rubric evaluation
- `adaptive_learning.py` — Rule-based adaptive task adjustments preserving completed history

---

## SQLite Database Schema (DB Browser for SQLite)

Tables in `backend/skilllens.db` (auto-created and seeded on startup):
1. `users` — Credentials (`password_hash`), 6-step onboarding profile columns & `profile_json` (`user_id`, unique `email` index)
2. `skills` — Per-user canonical skill rows (`proficiency`, `confidence`, `verification_status`, `record_json`)
3. `career_recommendations` — Top-3 career match snapshots (`user_id`)
4. `roadmaps` — 4/8/12-week roadmaps with task statuses and logged hours (`user_id`, `roadmap_id`)
5. `projects` — Recommended portfolio projects and evaluated GitHub repos (`user_id`, `project_id`)
6. `progress` — Readiness and learning activity event history (`user_id`)
7. `career_roles` — 10 curated career paths seeded from `data/career_roles.json`
8. `skill_gap_reports` — Computed skill gap reports per `(user_id, role_id)`

> To inspect or edit records visually, open `backend/skilllens.db` in **DB Browser for SQLite**.

---

## Project Structure

```text
SkillLens/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── database/
│   │   │   ├── sqlite_db.py
│   │   │   └── repository.py
│   │   ├── models/
│   │   ├── prompts/
│   │   │   └── templates.py
│   │   ├── routes/
│   │   │   ├── auth.py
│   │   │   ├── profile.py
│   │   │   ├── career_skills.py
│   │   │   ├── roadmap_progress.py
│   │   │   └── projects.py
│   │   ├── schemas/
│   │   │   └── models.py
│   │   ├── services/
│   │   │   ├── gemini_service.py
│   │   │   ├── profile_analyzer.py
│   │   │   ├── career_matcher.py
│   │   │   ├── skill_analyzer.py
│   │   │   ├── roadmap_generator.py
│   │   │   ├── project_recommender.py
│   │   │   ├── adaptive_learning.py
│   │   │   ├── career_engine.py
│   │   │   ├── github_service.py
│   │   │   ├── resume_parser.py
│   │   │   └── fallback_engine.py
│   │   ├── utils/
│   │   │   ├── auth.py
│   │   │   ├── rate_limit.py
│   │   │   └── skills_normalizer.py
│   │   └── main.py
│   ├── tests/
│   │   └── test_api_e2e.py
│   ├── .env.example
│   ├── main.py
│   └── requirements.txt
├── data/
│   └── career_roles.json
├── docs/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── .env.example
│   └── package.json
├── .gitignore
├── LICENSE
└── README.md
```

---

## Local Setup & Installation

### Prerequisites
- Python 3.12+
- Node.js 20+ and npm
- [DB Browser for SQLite](https://sqlitebrowser.org/) (optional, to visually inspect `backend/skilllens.db`)
- Google Gemini API Key (optional for deterministic fallback mode; required for live Gemini AI generation)

### 1. Backend Setup
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env with your SQLITE_DB_PATH, JWT_SECRET_KEY, and GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open `http://localhost:5173`.

### 3. Run Automated Tests
```bash
pytest backend/tests/test_api_e2e.py -c backend/pytest.ini -v
```

---

## API Documentation

Interactive Swagger/OpenAPI docs are served at `http://127.0.0.1:8000/docs`.

Base URL: `/api/v1`
- **Auth:** `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- **Profile:** `GET /profile`, `PUT /profile`, `POST /profile/resume`, `POST /profile/github`
- **Career:** `POST /career/recommend`, `GET /career/recommendations`, `GET /career/roles`
- **Skills:** `POST /skills/analyze`
- **Roadmap:** `POST /roadmap/generate`, `GET /roadmap`, `PUT /roadmap/task/{task_id}`
- **Projects:** `GET /projects`, `POST /projects/recommend`, `PUT /projects/{project_id}/status`, `POST /projects/evaluate`
- **Progress & Analytics:** `GET /progress`, `POST /progress/complete-task`, `GET /progress/analytics`, `POST /progress/analyze`, `GET /dashboard`, `POST /simulator`

---

## Deployment Instructions (Netlify + Render)

- **Live Frontend URL:** [https://deluxe-queijadas-50ac42.netlify.app](https://deluxe-queijadas-50ac42.netlify.app)

1. **Backend (Render):**
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment Variables: `SQLITE_DB_PATH=/var/data/skilllens.db` (attach a Render Persistent Disk mounted at `/var/data`), `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `CORS_ORIGINS=https://deluxe-queijadas-50ac42.netlify.app`
2. **Frontend (Netlify):**
   - Base Directory: `frontend`
   - Build Command: `npm run build`
   - Publish Directory: `dist` (with `frontend/public/_redirects` containing `/*  /index.html  200`)
   - Environment Variables: `VITE_API_BASE_URL=https://your-render-api.onrender.com`

---

## Screenshots & Demo Video

- **Demonstration Video:** [Watch SkillLens Demo Recording](https://drive.google.com/drive/folders/1O6D718kIt8DepAx28S9SAVRIy64HfoR0?usp=sharing)
- **Screenshots & Recordings Drive Folder:** [View All Screenshots & Recordings](https://drive.google.com/drive/folders/11rCZ7elXhf_4dMCKsTRFfIjL4sEFI58x?usp=drive_link)

### AI Career Intelligence
![AI Career Intelligence](docs/screenshots/ai_career_intelligence.jpg)

### Skill Gap Analyzer
![Skill Gap Analyzer](docs/screenshots/skill_gap_analyzer.jpg)

### AI Learning Roadmap
![AI Learning Roadmap](docs/screenshots/ai_learning_roadmap.jpg)

### Progress & Learning Analytics
![Progress & Learning Analytics](docs/screenshots/progress_analytics.png)

## Future Enhancements

- Interactive hands-on project sandboxes
- OAuth social sign-in and automated study reminders
- Peer-reviewed portfolio showcases and mentor feedback workflows
