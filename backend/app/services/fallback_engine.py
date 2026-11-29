"""Deterministic evidence-grounded fallbacks for Resume, GitHub, and Project Evaluation."""

import re
from typing import Any, Dict, List

from app.schemas.models import (
    ExtractedProject,
    ExtractedSkillFromAI,
    ProjectCategoryFeedback,
    ProjectEvaluationAI,
    ProjectRubricScores,
    ResumeExtractionAI,
)
from app.utils.skills_normalizer import normalize_skill_name

KNOWN_TECH_KEYWORDS = [
    "Python", "SQL", "MySQL", "PostgreSQL", "Excel", "Power BI", "Tableau",
    "Statistics", "Data Visualization", "Pandas", "NumPy", "Scikit-learn",
    "Machine Learning", "Deep Learning", "JavaScript", "TypeScript", "React",
    "React Native", "Flutter", "HTML/CSS", "Tailwind CSS", "Node.js", "FastAPI",
    "Git", "Docker", "Kubernetes", "Terraform", "Linux", "Java", "Spring Boot",
    "MongoDB", "AWS", "Azure", "GCP", "CI/CD", "Networking", "Cybersecurity", "APIs",
]


def fallback_resume_extraction(resume_text: str) -> ResumeExtractionAI:
    lower = resume_text.lower()
    detected: List[ExtractedSkillFromAI] = []
    seen = set()

    for kw in KNOWN_TECH_KEYWORDS:
        pattern = rf"(?<![a-z0-9]){re.escape(kw.lower())}(?![a-z0-9])"
        if re.search(pattern, lower):
            canon = normalize_skill_name(kw)
            if canon.lower() in seen:
                continue
            seen.add(canon.lower())
            snippet = "Mentioned in uploaded resume text."
            for line in resume_text.splitlines():
                if kw.lower() in line.lower():
                    snippet = f"Resume evidence: \"{line.strip()[:140]}\""
                    break
            strength = "moderate" if any(
                w in snippet.lower() for w in ("built", "analyzed", "developed", "dashboard", "project", "intern")
            ) else "weak"
            prof = 3.0 if strength == "moderate" else 2.0
            detected.append(
                ExtractedSkillFromAI(
                    name=canon,
                    category="Technical",
                    proficiency_estimate=prof,
                    evidence_description=snippet,
                    evidence_strength=strength,
                )
            )

    education = [
        line.strip()
        for line in resume_text.splitlines()
        if any(k in line.lower() for k in ("b.e", "b.tech", "b.sc", "university", "college", "institute", "cgpa", "gpa"))
    ][:4]

    projects: List[ExtractedProject] = []
    for line in resume_text.splitlines():
        if any(k in line.lower() for k in ("project", "dashboard", "analyzer", "prediction", "tracker", "system", "app")):
            projects.append(
                ExtractedProject(
                    name=line.strip()[:80],
                    description=line.strip()[:180],
                    technologies=[s.name for s in detected[:4]],
                    achievements=[],
                )
            )
        if len(projects) >= 3:
            break

    langs = [s.name for s in detected if s.name in {"Python", "SQL", "JavaScript", "TypeScript", "Java", "C++"}]
    tools = [s.name for s in detected if s.name not in langs]

    return ResumeExtractionAI(
        education=education or ["Academic details not explicitly formatted (please review/confirm)"],
        programming_languages=langs,
        frameworks_and_tools=tools,
        projects=projects,
        internships_and_experience=[],
        skills=detected,
        summary=f"Extracted {len(detected)} technical skills from uploaded resume for your confirmation.",
    )


def fallback_project_evaluation(role_name: str, repo_data: Dict[str, Any]) -> ProjectEvaluationAI:
    has_readme = repo_data.get("has_readme", False)
    readme_len = len(repo_data.get("readme_excerpt", ""))
    langs = repo_data.get("languages", [])
    entries = repo_data.get("root_entries", [])
    has_tests = any("test" in e.lower() for e in entries)
    has_reqs = any(
        k in e.lower() for e in entries for k in ("requirements.txt", "package.json", "pyproject.toml", "dockerfile")
    )

    doc_score = 82.0 if has_readme and readme_len > 300 else (58.0 if has_readme else 25.0)
    org_score = 78.0 if has_reqs and len(entries) >= 4 else 60.0
    tech_score = 76.0 if len(langs) >= 2 or has_tests else 64.0
    prob_score = 72.0 if repo_data.get("description") else 58.0
    rel_score = 75.0 if langs else 55.0

    strengths = []
    if has_readme:
        strengths.append("Includes a public README explaining repository context.")
    if langs:
        strengths.append(f"Demonstrates {', '.join(langs[:4])} in public repository source.")
    if has_reqs:
        strengths.append("Includes dependency/configuration manifest for reproducibility.")
    if not strengths:
        strengths.append("Publicly hosted on GitHub for transparent inspection.")

    weaknesses = []
    if not has_tests:
        weaknesses.append("No automated test directory/files detected at repository root.")
    if readme_len < 250:
        weaknesses.append("README documentation is brief; lacks architecture, setup, and sample results.")

    missing = []
    if not has_tests:
        missing.append("Unit/integration tests (e.g., pytest or Vitest/Jest)")
    if not has_reqs:
        missing.append("Explicit dependency lockfile or environment setup guide")
    if not any("license" in e.lower() for e in entries):
        missing.append("Open-source LICENSE and .env.example (if applicable)")

    return ProjectEvaluationAI(
        rubric_scores=ProjectRubricScores(
            technical_implementation=tech_score,
            code_organization=org_score,
            problem_solving=prob_score,
            documentation=doc_score,
            practical_relevance=rel_score,
        ),
        category_feedback=ProjectCategoryFeedback(
            technical_implementation=f"Observed languages ({', '.join(langs) or 'None detected'}) and {len(entries)} root entries.",
            code_organization="Root structure evaluated statically; modular folders and dependency manifests improve clarity.",
            problem_solving=f"Assessed against entry-level {role_name} portfolio expectations from description and README.",
            documentation="README presence and clarity checked statically." if has_readme else "Missing README reduces reviewer confidence.",
            practical_relevance=f"Relevant to {role_name} workflows if paired with measurable outcomes.",
        ),
        strengths=strengths,
        weaknesses=weaknesses or ["Limited commit/architecture context visible at root level."],
        missing_components=missing or ["Performance benchmarks or sample output screenshots in README"],
        actionable_improvements=[
            "Expand README with problem statement, architecture overview, setup steps, and key results.",
            "Add reproducible unit tests or validation checks.",
            "Include sample outputs or screenshots so reviewers can verify behavior quickly.",
        ],
        skills_demonstrated=[normalize_skill_name(l) for l in langs[:5]] or ["Git"],
    )
