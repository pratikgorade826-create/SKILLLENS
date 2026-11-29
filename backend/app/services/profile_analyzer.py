"""Student Profile Analyzer & Combined Resume + GitHub Analysis orchestration service."""

import io
import logging
from typing import List, Optional, Tuple
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.database import repository as repo
from app.prompts import templates
from app.schemas.models import (
    CombinedProfileAnalysisResponse,
    ProfileAnalysisAI,
    SkillEvidenceItem,
    SkillRecord,
    StudentProfile,
    utc_now_iso,
)
from app.services import ai_service, career_matcher
from app.services.gemini_service import gemini_service
from app.services.github_analyzer import analyze_github_profile_deep
from app.services.resume_parser import extract_resume_structured_signals, extract_text_from_resume
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name

logger = logging.getLogger("skilllens.profile_analyzer")


def anonymize_profile_context(profile: StudentProfile) -> str:
    """Build prompt-safe student context without sensitive PII like email or account secrets."""
    skills_list = [f"{t.name} ({t.category}, {t.proficiency}/5)" for t in profile.technical_skills]
    if not skills_list:
        skills_list = (
            profile.programming_languages
            + profile.frameworks
            + profile.databases
            + profile.tools
        )
    projects_str = "; ".join(
        f"{p.title} [{', '.join(p.technologies)}]" for p in profile.projects[:5]
    )
    return (
        f"Degree: {profile.degree or 'N/A'}, Branch: {profile.branch or 'N/A'}, "
        f"Year: {profile.academic_year or 'N/A'}, Experience Level: {profile.experience_level}. "
        f"Interests: {', '.join(profile.interests) or 'Not specified'}. "
        f"Preferred Roles: {', '.join(profile.preferred_roles) or profile.target_role_id or 'Open'}. "
        f"Weekly Hours: {profile.weekly_learning_hours}h, Duration: {profile.target_duration_weeks}w, "
        f"Learning Style: {profile.preferred_learning_style}. "
        f"Projects: {projects_str or 'None listed'}. "
        f"Internships: {len(profile.internships)}. "
        f"Claimed Skills: {', '.join(skills_list) or 'None listed'}."
    )


async def analyze_student_profile(
    profile: StudentProfile, skills: List[SkillRecord]
) -> Tuple[ProfileAnalysisAI, str, Optional[str]]:
    skills_summary = "\n".join(
        f"- {s.name}: proficiency {s.proficiency}/5, status={s.verification_status}, sources={s.evidence_sources}"
        for s in skills
    ) or "No skills recorded yet."

    def _fallback() -> ProfileAnalysisAI:
        verified = [s.name for s in skills if s.verification_status == "assessment_verified"]
        claimed = [s.name for s in skills if s.verification_status != "assessment_verified"]
        strengths: List[str] = []
        if verified:
            strengths.append(f"Assessment-verified proficiency in {', '.join(verified[:3])}.")
        if profile.projects:
            strengths.append(f"Hands-on project background ({len(profile.projects)} project(s) listed).")
        if profile.interests:
            strengths.append(f"Clear domain curiosity across {', '.join(profile.interests[:3])}.")
        if not strengths:
            strengths.append("Fresh starting canvas ready for guided onboarding and diagnostic baseline.")

        focus_areas: List[str] = []
        if claimed:
            focus_areas.append(f"Verify self-reported skills ({', '.join(claimed[:3])}) through diagnostic assessment.")
        if not profile.projects:
            focus_areas.append("Build 1-2 targeted portfolio projects to create practical evidence.")
        if not focus_areas:
            focus_areas.append("Continue closing target career skill gaps via weekly roadmap milestones.")

        rec_skills = [s.name for s in skills[:4]] or (
            profile.programming_languages[:3] + ["SQL", "Git"]
        )[:4]
        return ProfileAnalysisAI(
            summary=(
                f"{profile.experience_level}-level {profile.branch or 'technology'} student with "
                f"{len(skills)} recorded skill(s) ({len(verified)} assessment-verified) and "
                f"{profile.weekly_learning_hours}h/week available."
            ),
            strengths=strengths,
            focus_areas=focus_areas,
            recommended_assessment_skills=rec_skills,
        )

    if not gemini_service.is_configured():
        return _fallback(), "demo_fallback", "GEMINI_API_KEY not configured: using deterministic profile analyzer."

    try:
        prompt = templates.profile_analysis_prompt(
            anonymize_profile_context(profile), skills_summary
        )
        res = await gemini_service.generate_structured(prompt, ProfileAnalysisAI, timeout_sec=20.0)
        return res, "gemini", None
    except Exception as exc:
        logger.warning("Profile analysis Gemini fallback (%s)", exc)
        return _fallback(), "demo_fallback", f"Gemini unavailable ({type(exc).__name__}); using deterministic analyzer."


async def run_combined_profile_analysis(
    user_id: str,
    resume_filename: str,
    resume_bytes: bytes,
    github_url: str,
    apply_to_profile: bool = True,
) -> CombinedProfileAnalysisResponse:
    """Orchestrate Resume parsing + Deep GitHub inspection + Gemini combined analysis + SQLite persistence."""
    extracted_text, char_count = extract_text_from_resume(resume_filename, resume_bytes)
    resume_signals = extract_resume_structured_signals(extracted_text)

    # Privacy-safe operational log (no resume text or personal PII logged)
    logger.info(
        "Running combined profile analysis user=%s file=%s chars=%d",
        user_id,
        resume_filename,
        char_count,
    )

    github_data = await analyze_github_profile_deep(github_url, max_repos=8)

    roles = await repo.get_all_roles()
    role_names = [r.role_name for r in roles]

    ai_analysis, ai_mode, ai_note = await ai_service.generate_combined_profile_analysis(
        resume_filename=resume_filename,
        resume_text=extracted_text,
        resume_signals=resume_signals,
        github_data=github_data,
        target_roles=role_names,
    )

    skills_updated_count = 0
    if apply_to_profile:
        existing_profile = await repo.get_student_profile(user_id)
        before_skills = await repo.get_user_skills(user_id)
        by_norm = {s.normalized_name: s for s in before_skills}

        for sk in ai_analysis.technical_skills:
            canon = normalize_skill_name(sk.skill_name)
            if not canon:
                continue
            norm = canon.lower()
            src_label = (
                "Project evidence"
                if sk.evidence_source in ("GitHub", "Both")
                else "Resume evidence"
            )
            strength = (
                "strong"
                if sk.confidence_level == "High"
                else "moderate"
                if sk.confidence_level == "Medium"
                else "weak"
            )
            hint = 3.6 if sk.evidence_source == "Both" else (2.8 if sk.evidence_source == "GitHub" else 2.2)
            ev = SkillEvidenceItem(
                source=src_label,  # type: ignore[arg-type]
                description=sk.evidence_description[:240],
                strength=strength,  # type: ignore[arg-type]
                confidence_contribution=75 if sk.evidence_source == "Both" else (65 if sk.evidence_source == "GitHub" else 50),
            )
            merged = merge_skill_record(by_norm.get(norm), canon, ev, proficiency_hint=hint)
            if sk.evidence_source in ("GitHub", "Both"):
                merged.project_evidence_score = max(merged.project_evidence_score or 0.0, 72.0)
            if sk.evidence_source == "Both":
                merged.verified_evidence_score = max(merged.verified_evidence_score or 0.0, 76.0)
            by_norm[norm] = merged

        updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
        skills_updated_count = len(updated_skills)

        if existing_profile is not None:
            existing_profile.github_url = github_data["profile_url"]
            existing_profile.resume_filename = resume_filename
            existing_profile.resume_extracted_text_preview = extracted_text[:600]
            await repo.save_student_profile(user_id, existing_profile)

            role = (
                await repo.get_role_by_id(existing_profile.target_role_id)
                if existing_profile.target_role_id
                else None
            )
            prev_r = career_matcher.calculate_role_readiness(before_skills, role) if role else 0.0
            new_r = career_matcher.calculate_role_readiness(updated_skills, role) if role else 0.0
            await repo.log_progress_event(
                user_id=user_id,
                event_type="github",
                reason=f"Combined Resume ('{resume_filename}') & GitHub (@{github_data['username']}) profile analysis",
                previous_readiness=prev_r,
                new_readiness=new_r,
                skills_affected=[s.skill_name for s in ai_analysis.technical_skills[:6]],
            )

    record = CombinedProfileAnalysisResponse(
        id=repo.new_id("pan"),
        user_id=user_id,
        resume_filename=resume_filename,
        resume_char_count=char_count,
        github_username=github_data["username"],
        github_profile_url=github_data["profile_url"],
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        github_summary={
            "name": github_data.get("name", ""),
            "bio": github_data.get("bio", ""),
            "public_repos_count": github_data.get("public_repos_count", 0),
            "followers": github_data.get("followers", 0),
            "analyzed_repos_count": len(github_data.get("repos", [])),
            "pinned_repos": github_data.get("pinned_repos", []),
            "empty_or_inaccessible_repos": github_data.get("empty_or_inaccessible_repos", []),
            "language_breakdown": github_data.get("language_breakdown", []),
            "repos": [r.model_dump() for r in github_data.get("repos", [])],
        },
        analysis=ai_analysis,
        skills_updated_count=skills_updated_count,
        created_at=utc_now_iso(),
    )

    await repo.save_profile_analysis(record)
    return record


def build_profile_analysis_pdf(record: CombinedProfileAnalysisResponse) -> bytes:
    """Render a clean downloadable PDF report from a stored CombinedProfileAnalysisResponse."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        rightMargin=44,
        leftMargin=44,
        topMargin=44,
        bottomMargin=44,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SkillLensTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "SkillLensH2",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "SkillLensBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "SkillLensMeta",
        parent=styles["BodyText"],
        fontSize=8.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )

    a = record.analysis
    story = [
        Paragraph("SkillLens - AI Resume & GitHub Profile Report", title_style),
        Paragraph(
            f"Resume: {escape(record.resume_filename)} | GitHub: @{escape(record.github_username)} | "
            f"Mode: {escape(record.ai_mode)} | Generated: {escape(record.created_at[:19])} UTC",
            meta_style,
        ),
        Paragraph("1. Professional Summary", h2_style),
        Paragraph(escape(a.professional_summary), body_style),
        Paragraph("2. Overall Profile Assessment", h2_style),
        Paragraph(
            f"<b>Experience Level:</b> {escape(a.overall_assessment.experience_level)}<br/>"
            f"<b>Strongest Area:</b> {escape(a.overall_assessment.strongest_area)}<br/>"
            f"<b>Best Project:</b> {escape(a.overall_assessment.best_project)}<br/>"
            f"<b>Main Improvement Area:</b> {escape(a.overall_assessment.improvement_area)}<br/>"
            f"<b>Summary:</b> {escape(a.overall_assessment.summary)}",
            body_style,
        ),
    ]

    if a.technical_skills:
        story.append(Paragraph("3. Technical Skills & Evidence Sources", h2_style))
        for sk in a.technical_skills[:25]:
            story.append(
                Paragraph(
                    f"• <b>{escape(sk.skill_name)}</b> ({escape(sk.category)}) — "
                    f"[{escape(sk.evidence_source)} | {escape(sk.confidence_level)}]: "
                    f"{escape(sk.evidence_description)}",
                    body_style,
                )
            )

    if a.projects:
        story.append(Paragraph("4. Project Portfolio Analysis", h2_style))
        for p in a.projects[:10]:
            techs = ", ".join(p.technologies_used)
            story.append(
                Paragraph(
                    f"• <b>{escape(p.project_name)}</b> ({escape(p.activity_status)}, {escape(p.evidence_source)}): "
                    f"{escape(p.project_objective)} | Tech: {escape(techs)}",
                    body_style,
                )
            )

    if a.strengths:
        story.append(Paragraph("5. Strengths", h2_style))
        for st in a.strengths:
            story.append(Paragraph(f"• {escape(st)}", body_style))

    if a.skill_gaps:
        story.append(Paragraph("6. Skill Gaps & Improvement Suggestions", h2_style))
        for g in a.skill_gaps:
            story.append(
                Paragraph(
                    f"• <b>{escape(g.area)}</b> [{escape(g.gap_type)}]: {escape(g.description)} "
                    f"<i>Suggestion: {escape(g.suggestion)}</i>",
                    body_style,
                )
            )

    if a.career_recommendations:
        story.append(Paragraph("7. Top Career Recommendations", h2_style))
        for cr in a.career_recommendations[:3]:
            story.append(
                Paragraph(
                    f"• <b>{escape(cr.role_name)}</b>: {escape(cr.why_it_matches)} "
                    f"(Next skills: {escape(', '.join(cr.required_additional_skills))})",
                    body_style,
                )
            )

    story.append(Paragraph("8. Resume vs GitHub Comparison", h2_style))
    cmp = a.resume_github_comparison
    story.append(
        Paragraph(
            f"<b>Verified in Both:</b> {escape(', '.join(cmp.verified_skills) or 'None')}<br/>"
            f"<b>Resume Only:</b> {escape(', '.join(cmp.resume_only_skills) or 'None')}<br/>"
            f"<b>GitHub Only:</b> {escape(', '.join(cmp.github_only_skills) or 'None')}",
            body_style,
        )
    )

    if a.evidence_limitations:
        story.append(Paragraph("9. Evidence Limitations", h2_style))
        for lim in a.evidence_limitations:
            story.append(Paragraph(f"• {escape(lim)}", body_style))

    story.append(Spacer(1, 8))
    doc.build(story)
    return buf.getvalue()
