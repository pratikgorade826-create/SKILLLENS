import io
import os
import pytest
from docx import Document
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.utils.demo_seed import build_demo_resume_pdf_bytes


@pytest.fixture(autouse=True)
def isolated_sqlite_db(tmp_path):
    """Ensure each test run uses an isolated temporary SQLite database file."""
    db_file = tmp_path / "test_skilllens.db"
    os.environ["SQLITE_DB_PATH"] = str(db_file)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _build_docx_resume(lines: list[str]) -> bytes:
    doc = Document()
    for ln in lines:
        doc.add_paragraph(ln)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_and_auth(client: TestClient, name: str, email: str, password: str = "Pass@1234"):
    r = client.post(
        "/api/v1/auth/register",
        json={"full_name": name, "email": email, "password": password},
    )
    assert r.status_code == 201, r.text
    data = r.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    return data["user"]["user_id"], headers


def _complete_mandatory_onboarding(
    client: TestClient,
    headers: dict,
    full_name: str,
    college: str,
    degree: str,
    career_domain: str,
    career_interest: str,
    preferred_roles: list[str],
    experience_level: str,
    weekly_hours: int,
    resume_lines: list[str],
    github_url: str = "https://github.com/octocat",
):
    r1 = client.post(
        "/api/v1/onboarding/personal",
        headers=headers,
        json={
            "full_name": full_name,
            "education_level": "B.Tech",
            "college": college,
            "degree": degree,
            "graduation_year": 2027,
            "career_interest": career_interest,
            "career_domain": career_domain,
        },
    )
    assert r1.status_code == 200, r1.text

    docx_bytes = _build_docx_resume(resume_lines)
    r2 = client.post(
        "/api/v1/onboarding/resume",
        headers=headers,
        files={
            "file": (
                f"{full_name.split()[0].lower()}_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["has_resume"] is True

    r3 = client.post(
        "/api/v1/onboarding/github",
        headers=headers,
        json={"github_url": github_url},
    )
    assert r3.status_code == 200, r3.text
    assert r3.json()["has_github"] is True

    r4 = client.post(
        "/api/v1/onboarding/preferences",
        headers=headers,
        json={
            "preferred_roles": preferred_roles,
            "experience_level": experience_level,
            "weekly_learning_hours": weekly_hours,
            "target_duration_weeks": 8,
            "career_goals": f"Grow into a verified {preferred_roles[0]}",
            "preferred_learning_style": "Hands-on Projects",
        },
    )
    assert r4.status_code == 200, r4.text

    r5 = client.post("/api/v1/onboarding/analyze", headers=headers)
    assert r5.status_code == 200, r5.text
    return r5.json()


def test_health_and_roles():
    with TestClient(app) as client:
        r_health = client.get("/api/v1/health")
        assert r_health.status_code == 200
        h = r_health.json()
        assert h["status"] == "ok"
        assert h["database"]["mode"] == "sqlite"
        for tbl in (
            "users",
            "user_onboarding",
            "user_resumes",
            "github_profiles",
            "master_profiles",
            "assessments",
            "career_recommendations",
            "roadmaps",
            "projects",
            "progress",
            "user_progress",
            "chat_messages",
            "profile_analyses",
        ):
            assert tbl in h["database"]["tables"]

        r_roles = client.get("/api/v1/career/roles")
        assert r_roles.status_code == 200
        assert len(r_roles.json()["roles"]) == 10


def test_registration_validation_and_mandatory_onboarding_gate():
    with TestClient(app) as client:
        # Unauthenticated requests rejected with 401
        assert client.get("/api/v1/profile").status_code == 401
        assert client.get("/api/v1/dashboard").status_code == 401
        assert client.get("/api/v1/onboarding/status").status_code == 401

        # Weak password rejected with 422
        r_weak = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Weak Pw", "email": "weak@example.com", "password": "weak"},
        )
        assert r_weak.status_code == 422

        # Register valid new user
        _, headers = _register_and_auth(client, "Gated User", "gated@example.com")

        # Duplicate email rejected cleanly with 409
        r_dup = client.post(
            "/api/v1/auth/register",
            json={"full_name": "Gated User", "email": "gated@example.com", "password": "Pass@1234"},
        )
        assert r_dup.status_code == 409

        # New user MUST be blocked by backend (403) before completing onboarding + Master Profile
        for gated_ep in ("/api/v1/dashboard", "/api/v1/career/recommendations", "/api/v1/roadmap", "/api/v1/chat/history"):
            assert client.get(gated_ep, headers=headers).status_code == 403
        for gated_post in ("/api/v1/assessment/generate", "/api/v1/career/recommend", "/api/v1/skills/analyze"):
            assert client.post(gated_post, headers=headers, json={}).status_code == 403

        # Cannot trigger Master Profile analysis before completing Steps 1-4
        r_early = client.post("/api/v1/onboarding/analyze", headers=headers)
        assert r_early.status_code == 400


def test_end_to_end_master_profile_and_all_7_features():
    with TestClient(app) as client:
        _, h_a = _register_and_auth(client, "Aarav Verma", "master_aarav@example.com")

        onb_res = _complete_mandatory_onboarding(
            client,
            h_a,
            full_name="Aarav Verma",
            college="COEP Technological University",
            degree="Computer Science & Engineering",
            career_domain="Artificial Intelligence & Machine Learning",
            career_interest="Python, Machine Learning, FastAPI",
            preferred_roles=["AI/ML Engineer"],
            experience_level="Beginner",
            weekly_hours=10,
            resume_lines=[
                "Aarav Verma - B.Tech Computer Science, COEP Technological University (2027)",
                "Skills: Python, SQL, Machine Learning, Pandas, Git",
                "Project: Student Marks Predictor using Scikit-learn and Python",
                "Internship: Data Analytics Intern at TechWorks (2 months)",
            ],
            github_url="https://github.com/octocat",
        )
        mp = onb_res["master_profile"]
        assert mp["profile_version"] == 1
        assert len(mp["professional_summary"]) >= 80
        assert len(onb_res["top_career_matches"]) == 3
        assert onb_res["roadmap_preview"] is not None

        # Dashboard unlocked after onboarding!
        r_dash = client.get("/api/v1/dashboard", headers=h_a)
        assert r_dash.status_code == 200
        assert r_dash.json()["master_profile"]["profile_version"] == 1
        assert r_dash.json()["user"]["profile_completed"] is True

        # Feature A: Adaptive AI Skill Assessment driven by Master Profile
        r_asmt = client.post(
            "/api/v1/assessment/generate",
            headers=h_a,
            json={"num_questions": 5},
        )
        assert r_asmt.status_code == 200, r_asmt.text
        asmt = r_asmt.json()
        assert len(asmt["questions"]) == 5
        for q in asmt["questions"]:
            assert "correct_answer" not in q
            assert len(q["options"]) == 4

        r_sub = client.post(
            "/api/v1/assessment/submit",
            headers=h_a,
            json={
                "assessment_id": asmt["assessment_id"],
                "answers": [{"question_id": q["question_id"], "answer": q["options"][0]} for q in asmt["questions"]],
            },
        )
        assert r_sub.status_code == 200, r_sub.text
        assert len(r_sub.json()["adaptive_recommendations"]) >= 1

        # Feature B & C: Career Recommendations & Skill Gap Analysis
        assert client.post("/api/v1/career/recommend", headers=h_a).status_code == 200
        r_gap = client.post("/api/v1/skills/analyze", headers=h_a, json={"role_id": "ai-ml-engineer"})
        assert r_gap.status_code == 200
        assert len(r_gap.json()["items"]) >= 3

        # Feature D: Roadmap & Task Completion
        r_map = client.post(
            "/api/v1/roadmap/generate",
            headers=h_a,
            json={"role_id": "ai-ml-engineer", "weekly_hours": 10, "duration_weeks": 8},
        )
        assert r_map.status_code == 200
        first_task = r_map.json()["weeks"][0]["tasks"][0]
        r_task = client.put(
            f"/api/v1/roadmap/task/{first_task['task_id']}",
            headers=h_a,
            json={"status": "completed", "hours_spent": 2.5},
        )
        assert r_task.status_code == 200
        assert r_task.json()["analytics"]["completed_tasks"] == 1

        # Feature E: Project Recommendations
        r_proj = client.post("/api/v1/projects/recommend", headers=h_a, json={"role_id": "ai-ml-engineer"})
        assert r_proj.status_code == 200
        assert len(r_proj.json()["projects"]) >= 1

        # Feature F: AI Career Chatbot referencing Master Profile
        r_chat = client.post(
            "/api/v1/chat",
            headers=h_a,
            json={"message": "Which skill should I learn next based on my profile and roadmap?"},
        )
        assert r_chat.status_code == 200, r_chat.text
        assert len(r_chat.json()["reply_message"]["content"]) > 30
        assert len(r_chat.json()["history"]) == 2

        # Feature G: Progress Tracking & Settings Master Profile Reanalysis preserves history
        r_prog = client.get("/api/v1/progress/analytics", headers=h_a)
        assert r_prog.status_code == 200
        assert r_prog.json()["completed_tasks"] == 1

        r_regen = client.post("/api/v1/onboarding/analyze?regenerate=true", headers=h_a)
        assert r_regen.status_code == 200, r_regen.text
        regen_data = r_regen.json()
        assert regen_data["master_profile"]["profile_version"] == 2
        assert regen_data["reanalysis_summary"]["preserved_completed_tasks"] == 1
        assert regen_data["reanalysis_summary"]["preserved_assessments_count"] == 1


def test_multi_user_isolation_and_combined_analyzer():
    with TestClient(app) as client:
        _, h_u1 = _register_and_auth(client, "Riya Kulkarni", "riya_multi@example.com")
        _, h_u2 = _register_and_auth(client, "Kabir Nair", "kabir_multi@example.com")

        _complete_mandatory_onboarding(
            client,
            h_u1,
            full_name="Riya Kulkarni",
            college="PICT Pune",
            degree="Information Technology",
            career_domain="Full Stack & Web Development",
            career_interest="React, TypeScript, Node.js",
            preferred_roles=["Full Stack Developer"],
            experience_level="Intermediate",
            weekly_hours=12,
            resume_lines=[
                "Riya Kulkarni - B.E. Information Technology, PICT Pune",
                "Skills: JavaScript, TypeScript, React, HTML/CSS, Node.js, Git",
                "Project: Ecommerce React Dashboard with Stripe checkout",
            ],
            github_url="https://github.com/octocat",
        )

        # User 2 stays isolated & blocked until User 2 completes their own onboarding
        assert client.get("/api/v1/dashboard", headers=h_u2).status_code == 403
        assert client.get("/api/v1/onboarding/master-profile", headers=h_u2).status_code == 404

        _complete_mandatory_onboarding(
            client,
            h_u2,
            full_name="Kabir Nair",
            college="VIT Vellore",
            degree="Cybersecurity",
            career_domain="Cybersecurity",
            career_interest="Linux, Network Security, Python",
            preferred_roles=["Cybersecurity Analyst"],
            experience_level="Intermediate",
            weekly_hours=8,
            resume_lines=[
                "Kabir Nair - B.Tech Cybersecurity, VIT Vellore",
                "Skills: Python, Linux, Networking, Cybersecurity",
            ],
            github_url="https://github.com/octocat",
        )

        d1 = client.get("/api/v1/dashboard", headers=h_u1).json()
        d2 = client.get("/api/v1/dashboard", headers=h_u2).json()
        assert d1["user"]["full_name"] == "Riya Kulkarni"
        assert d2["user"]["full_name"] == "Kabir Nair"
        assert d1["target_role"]["role_id"] == "full-stack-developer"
        assert d2["target_role"]["role_id"] == "cybersecurity-analyst"

        # Combined Resume + GitHub analyzer PDF & isolation test
        pdf_bytes = build_demo_resume_pdf_bytes()
        r_comb = client.post(
            "/api/profile/analyze",
            headers=h_u1,
            data={"github_url": "https://github.com/octocat"},
            files={"resume": ("riya_resume.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_comb.status_code == 200, r_comb.text
        pan_id = r_comb.json()["id"]
        assert client.get(f"/api/v1/profile/analyses/{pan_id}", headers=h_u2).status_code == 404
        r_pdf = client.get(f"/api/v1/profile/analyses/{pan_id}/pdf", headers=h_u1)
        assert r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF-")
