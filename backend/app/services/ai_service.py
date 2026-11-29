"""Reusable AI service for combined Resume + GitHub Profile Analysis with structured JSON validation and grounded fallback."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from app.prompts import templates
from app.schemas.models import (
    CombinedCareerRecItem,
    CombinedEducationItem,
    CombinedExperienceItem,
    CombinedProfileAnalysisAI,
    CombinedProjectItem,
    CombinedSkillCategory,
    CombinedSkillGapItem,
    CombinedSkillItem,
    GithubRepoDetailed,
    OverallProfileAssessment,
    ResumeGithubComparison,
)
from app.services.gemini_service import gemini_service
from app.utils.skills_normalizer import normalize_skill_name

logger = logging.getLogger("skilllens.ai_service")

CATEGORY_MAP: Dict[str, CombinedSkillCategory] = {
    "python": "Programming Languages",
    "javascript": "Programming Languages",
    "typescript": "Programming Languages",
    "java": "Programming Languages",
    "c++": "Programming Languages",
    "c": "Programming Languages",
    "go": "Programming Languages",
    "react": "Frontend Development",
    "next.js": "Frontend Development",
    "html/css": "Frontend Development",
    "tailwind css": "Frontend Development",
    "vite": "Frontend Development",
    "fastapi": "Backend Development",
    "django": "Backend Development",
    "flask": "Backend Development",
    "node.js": "Backend Development",
    "express": "Backend Development",
    "rest apis": "Backend Development",
    "graphql": "Backend Development",
    "sql": "Databases",
    "postgresql": "Databases",
    "mongodb": "Databases",
    "sqlite": "Databases",
    "redis": "Databases",
    "machine learning": "AI and Machine Learning",
    "deep learning": "AI and Machine Learning",
    "pytorch": "AI and Machine Learning",
    "tensorflow": "AI and Machine Learning",
    "scikit-learn": "AI and Machine Learning",
    "pandas": "AI and Machine Learning",
    "numpy": "AI and Machine Learning",
    "nlp": "AI and Machine Learning",
    "google gemini sdk": "AI and Machine Learning",
    "langchain": "AI and Machine Learning",
    "docker": "Cloud and DevOps",
    "kubernetes": "Cloud and DevOps",
    "aws": "Cloud and DevOps",
    "gcp": "Cloud and DevOps",
    "linux": "Cloud and DevOps",
    "git": "Developer Tools",
}


def _categorize_skill(skill: str) -> CombinedSkillCategory:
    return CATEGORY_MAP.get(skill.lower(), "Other Technical Skills")


def _fallback_combined_analysis(
    resume_filename: str,
    resume_signals: Dict[str, Any],
    github_data: Dict[str, Any],
    target_roles: List[str],
) -> CombinedProfileAnalysisAI:
    """Evidence-strict deterministic analyzer when Gemini is unavailable or fails validation."""
    resume_techs: List[str] = list(
        dict.fromkeys(normalize_skill_name(t) or t for t in resume_signals.get("detected_technologies", []))
    )
    repos: List[GithubRepoDetailed] = github_data.get("repos", [])
    username: str = github_data.get("username", "unknown")

    github_tech_repos: Dict[str, List[str]] = {}
    for repo in repos:
        combined = list(dict.fromkeys([*repo.languages_used, *repo.detected_frameworks]))
        for tech in combined:
            canon = normalize_skill_name(tech) or tech
            github_tech_repos.setdefault(canon, []).append(repo.name)

    resume_set = {s.lower(): s for s in resume_techs}
    github_set = {s.lower(): s for s in github_tech_repos.keys()}
    both_keys = sorted(set(resume_set.keys()) & set(github_set.keys()))
    resume_only_keys = sorted(set(resume_set.keys()) - set(github_set.keys()))
    github_only_keys = sorted(set(github_set.keys()) - set(resume_set.keys()))

    technical_skills: List[CombinedSkillItem] = []
    for k in both_keys:
        name = resume_set[k]
        r_names = ", ".join(github_tech_repos[k][:3]) if k in github_tech_repos else ", ".join(github_tech_repos.get(name, [])[:3])
        technical_skills.append(
            CombinedSkillItem(
                skill_name=name,
                category=_categorize_skill(name),
                evidence_source="Both",
                evidence_description=f"Listed in resume '{resume_filename}' and observed in public GitHub repo(s): {r_names or 'public repos'}.",
                confidence_level="High",
            )
        )
    for k in github_only_keys:
        name = github_set[k]
        r_names = ", ".join(github_tech_repos.get(name, [])[:3])
        technical_skills.append(
            CombinedSkillItem(
                skill_name=name,
                category=_categorize_skill(name),
                evidence_source="GitHub",
                evidence_description=f"Observed in public repository metadata/code ({r_names}); not explicitly highlighted on resume.",
                confidence_level="Medium",
            )
        )
    for k in resume_only_keys:
        name = resume_set[k]
        technical_skills.append(
            CombinedSkillItem(
                skill_name=name,
                category=_categorize_skill(name),
                evidence_source="Resume",
                evidence_description=f"Mentioned in resume '{resume_filename}'; no public GitHub repository evidence inspected for this skill.",
                confidence_level="Limited Evidence",
            )
        )

    sec_lines = resume_signals.get("section_evidence_lines", {})
    education: List[CombinedEducationItem] = [
        CombinedEducationItem(
            degree=ln[:120],
            institution="Extracted from Resume",
            details=ln,
            evidence_source="Resume",
        )
        for ln in sec_lines.get("education", [])[:3]
    ]

    experience: List[CombinedExperienceItem] = []
    for key, etype in (
        ("experience", "Internship"),
        ("certifications", "Certification"),
        ("hackathons", "Hackathon"),
        ("achievements", "Achievement"),
        ("leadership", "Leadership"),
    ):
        for ln in sec_lines.get(key, [])[:3]:
            experience.append(
                CombinedExperienceItem(
                    title=ln[:90],
                    organization="Resume Record",
                    entry_type=etype,  # type: ignore[arg-type]
                    highlights=[ln],
                    evidence_source="Resume",
                )
            )

    projects: List[CombinedProjectItem] = []
    for repo in repos[:6]:
        techs = list(dict.fromkeys([*repo.languages_used, *repo.detected_frameworks]))
        projects.append(
            CombinedProjectItem(
                project_name=repo.name,
                project_objective=repo.description or "Public GitHub repository analyzed from metadata and README.",
                technologies_used=techs,
                problem_solved=repo.description or "Purpose not detailed in repository description.",
                features_identified=[repo.readme_excerpt[:160]] if repo.readme_excerpt else [],
                github_url=repo.html_url,
                project_strengths=[
                    *(["Includes README documentation."] if repo.has_readme else []),
                    *(["Shows active or structured repository history."] if not repo.is_empty else []),
                ],
                possible_improvements=(
                    ["Add a structured README with architecture, setup steps, and usage examples."]
                    if not repo.has_readme
                    else ["Add automated tests and deployment screenshots to strengthen portfolio readiness."]
                ),
                activity_status=repo.activity_status,
                evidence_source="GitHub",
            )
        )

    verified_names = [resume_set[k] for k in both_keys]
    resume_only_names = [resume_set[k] for k in resume_only_keys]
    github_only_names = [github_set[k] for k in github_only_keys]

    limitations: List[str] = list(github_data.get("limitations", []))
    limitations.append(
        "Generated using deterministic fallback parser because structured AI synthesis was unavailable; narrative depth may be concise."
    )

    exp_level = "Intermediate" if len(verified_names) >= 3 and len(repos) >= 3 else "Beginner"
    best_proj = repos[0].name if repos else (sec_lines.get("projects", ["Resume Project"])[0][:60] if sec_lines.get("projects") else "Not enough public project evidence")
    top_skills_str = ", ".join((verified_names or resume_techs or list(github_tech_repos.keys()))[:5]) or "general software fundamentals"

    summary_text = (
        f"Based on the uploaded resume ({resume_filename}) and public GitHub profile @{username}, "
        f"the candidate demonstrates practical familiarity with {top_skills_str}. "
        f"Across {len(repos)} inspected public repositories and {len(technical_skills)} identified technical skills, "
        f"{len(verified_names)} skill(s) show dual support in both the resume and public code repositories, while "
        f"{len(resume_only_names)} resume-listed skill(s) lack public repository evidence on GitHub. "
        f"The portfolio highlights work centered around {best_proj} with current evidence supporting an overall "
        f"{exp_level} standing. Expanding repository documentation, adding project-backed proof for resume-only skills, "
        f"and targeting one cohesive production-ready capstone will materially strengthen technical visibility."
    )

    skill_gaps: List[CombinedSkillGapItem] = []
    if resume_only_names:
        skill_gaps.append(
            CombinedSkillGapItem(
                area=", ".join(resume_only_names[:4]),
                gap_type="Missing Evidence",
                description="Mentioned on the resume without corresponding public GitHub repository evidence.",
                suggestion="Publish or link sample repositories demonstrating these tools with clear READMEs.",
            )
        )
    missing_docs = [r.name for r in repos if not r.has_readme and not r.is_empty]
    if missing_docs:
        skill_gaps.append(
            CombinedSkillGapItem(
                area="Repository Documentation & Architecture Notes",
                gap_type="Limited Project Experience",
                description=f"Public repo(s) {', '.join(missing_docs[:3])} lack a README explaining problem scope and features.",
                suggestion="Document problem statements, architecture decisions, and run instructions in every pinned repo.",
            )
        )
    if not skill_gaps:
        skill_gaps.append(
            CombinedSkillGapItem(
                area="Production Testing & Deployment",
                gap_type="Needs Improvement",
                description="Limited explicit test suites or cloud deployment workflows detected across inspected sources.",
                suggestion="Add CI test workflows and containerized deployment scripts to top projects.",
            )
        )

    rec_roles = target_roles[:3] or ["Full Stack Developer", "Backend Developer", "AI/ML Engineer"]
    career_recs = [
        CombinedCareerRecItem(
            role_name=role,
            why_it_matches=f"Aligns with candidate's documented focus in {top_skills_str}.",
            supporting_evidence=[
                f"{len(verified_names)} cross-verified skill(s) across resume and GitHub",
                f"{len(repos)} public repositories inspected on @{username}",
            ],
            required_additional_skills=["Automated Testing", "System Design", "CI/CD Pipelines"],
            learning_path=[
                "Beginner: Consolidate core language fluency and structured Git workflows.",
                "Intermediate: Ship end-to-end APIs/apps with automated tests and persistent databases.",
                "Advanced: Deploy observable production services with clean documentation and benchmarks.",
            ],
        )
        for role in rec_roles
    ]

    return CombinedProfileAnalysisAI(
        professional_summary=summary_text,
        education=education,
        technical_skills=technical_skills,
        experience=experience,
        projects=projects,
        strengths=[
            f"Consistent multi-source signals for {', '.join(verified_names[:4])}."
            if verified_names
            else f"Technical foundation extracted across {len(technical_skills)} identified skill(s).",
            f"Public code portfolio on GitHub (@{username}) with {len(repos)} inspected non-fork repositories.",
            *(
                [f"Includes documented resume background across {len(sec_lines.get('projects', []))} project mention(s)."]
                if sec_lines.get("projects")
                else []
            ),
        ],
        skill_gaps=skill_gaps,
        career_recommendations=career_recs,
        resume_github_comparison=ResumeGithubComparison(
            verified_skills=verified_names,
            resume_only_skills=resume_only_names,
            github_only_skills=github_only_names,
            project_differences=[
                ln[:140] for ln in sec_lines.get("projects", [])[:3]
            ] if sec_lines.get("projects") and not repos else [],
            items_to_verify=(
                [f"Confirm practical examples or private coursework backing: {', '.join(resume_only_names[:5])}"]
                if resume_only_names
                else []
            ),
        ),
        overall_assessment=OverallProfileAssessment(
            experience_level=exp_level,  # type: ignore[arg-type]
            strongest_area=top_skills_str.split(",")[0].strip() if top_skills_str else "Software Development",
            best_project=best_proj,
            improvement_area="Publishing end-to-end tested projects with READMEs for unverified resume skills",
            summary=(
                f"Assessed at {exp_level} level based strictly on extracted resume items and {len(repos)} public "
                f"GitHub repositories for @{username}."
            ),
        ),
        evidence_limitations=list(dict.fromkeys(limitations)),
    )


async def generate_combined_profile_analysis(
    resume_filename: str,
    resume_text: str,
    resume_signals: Dict[str, Any],
    github_data: Dict[str, Any],
    target_roles: List[str],
) -> Tuple[CombinedProfileAnalysisAI, str, Optional[str]]:
    """Run Gemini structured JSON analysis on Resume + GitHub evidence with strict validation & fallback."""
    if not gemini_service.is_configured():
        return (
            _fallback_combined_analysis(resume_filename, resume_signals, github_data, target_roles),
            "demo_fallback",
            "GEMINI_API_KEY not configured: generated evidence-strict deterministic profile report.",
        )

    github_payload = {
        "username": github_data.get("username"),
        "profile_url": github_data.get("profile_url"),
        "bio": github_data.get("bio"),
        "public_repos_count": github_data.get("public_repos_count"),
        "followers": github_data.get("followers"),
        "pinned_repos": github_data.get("pinned_repos", []),
        "empty_or_inaccessible_repos": github_data.get("empty_or_inaccessible_repos", []),
        "language_breakdown": github_data.get("language_breakdown", []),
        "limitations": github_data.get("limitations", []),
        "repositories": [
            r.model_dump() for r in github_data.get("repos", [])
        ],
    }

    prompt = templates.combined_profile_analysis_prompt(
        resume_filename=resume_filename,
        resume_text=resume_text,
        resume_signals_json=json.dumps(resume_signals, indent=2),
        github_profile_json=json.dumps(github_payload, indent=2),
        target_roles_catalogue=target_roles,
    )

    try:
        ai_result = await gemini_service.generate_structured(
            prompt,
            CombinedProfileAnalysisAI,
            timeout_sec=45.0,
            max_retries=1,
        )
        # Ensure GitHub/system limitations are preserved alongside Gemini observations
        merged_limits = list(
            dict.fromkeys([*ai_result.evidence_limitations, *github_data.get("limitations", [])])
        )
        ai_result = ai_result.model_copy(update={"evidence_limitations": merged_limits})
        return ai_result, "gemini", None
    except Exception as exc:
        logger.warning("Combined profile Gemini analysis fallback (%s)", type(exc).__name__)
        return (
            _fallback_combined_analysis(resume_filename, resume_signals, github_data, target_roles),
            "demo_fallback",
            f"Gemini structured analysis fallback activated ({type(exc).__name__}); built deterministic evidence report.",
        )
