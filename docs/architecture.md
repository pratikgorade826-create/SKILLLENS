# SkillLens AI — System Architecture

## 1. Architectural Principles

SkillLens AI separates **deterministic career analytics** from **structured generative AI explanations**:

1. **Source of Truth (`data/career_roles.json` -> `career_roles` collection):** All 10 entry-level technology roles, required/preferred skills, importance tiers, and weights live in a curated dataset. Gemini never invents role requirements or readiness scores.
2. **Evidence Hierarchy (`skills_normalizer.py` & `career_engine.py`):**
   - `Self-reported` (multiplier `0.65`)
   - `Resume evidence` (multiplier `0.78`)
   - `Project evidence` (multiplier `0.90`)
   - `Assessment verified` (multiplier `1.00`)
3. **Structured AI Services (`gemini_service.py`):** Uses the official `google-genai` Python SDK with `response_mime_type="application/json"` and Pydantic schemas (`response_schema`). Any fallback when `GEMINI_API_KEY` is absent or unavailable is explicitly tagged as `ai_mode: "demo_fallback"`.
4. **Honesty & Safety:**
   - Assessment endpoints never expose `correct_answer` prior to submission.
   - GitHub analysis and Project Evaluator strictly state they inspect public metadata, file trees, and READMEs without executing source code or accessing private repos.
   - Roadmap URLs are validated against an allowlist of verified learning domains (`sanitize_resource_url`); unverified URLs are stripped in favor of `suggested_search_term`.

## 2. Component Diagram

```
React + TypeScript + Vite (Tailwind, Recharts, Framer Motion)
        │  REST / JSON / Multipart FormData (/api/*)
        ▼
FastAPI Backend (backend/main.py, app/api/routes.py)
  ├── Resume Parser (PyMuPDF + pypdf + python-docx)
  ├── GitHub Service (httpx async -> GitHub REST API v3)
  ├── Deterministic Career & Readiness Engine (career_engine.py)
  ├── Gemini Structured AI Service (google-genai + Pydantic)
  └── SQLite Repository Layer (9 relational tables in skilllens.db; DB Browser compatible)
```

## 3. Readiness & Match Formulas

- **Job Readiness Score (0–100%):**
  `85% * Required Skills Coverage + 15% * Preferred Skills Coverage`
  where each skill contributes `weight_norm * min(1.0, current_proficiency / required_proficiency) * evidence_multiplier`.
- **Career Match Score (0–100%):**
  Combines `65%` emerging skill potential + `35%` interest, preferred domain, and academic alignment — intentionally distinct from current Job Readiness.
