"""Adaptive AI Skill Assessment routes driven by the authenticated user's Master Profile."""

from fastapi import APIRouter, Depends, HTTPException

from app.database import repository as repo
from app.schemas.models import (
    AssessmentGenerateRequest,
    AssessmentGenerateResponse,
    AssessmentHistoryItem,
    AssessmentQuestionPublic,
    AssessmentSubmitRequest,
    AssessmentSubmitResponse,
    SkillEvidenceItem,
    utc_now_iso,
)
from app.services import adaptive_learning, assessment_engine, career_matcher
from app.services.personalization_service import build_personalized_context
from app.utils.auth import require_completed_onboarding
from app.utils.skills_normalizer import merge_skill_record, normalize_skill_name

router = APIRouter(prefix="/assessment", tags=["Adaptive Skill Assessment"])


@router.post("/generate", response_model=AssessmentGenerateResponse)
async def generate_assessment(
    payload: AssessmentGenerateRequest = AssessmentGenerateRequest(),
    user_id: str = Depends(require_completed_onboarding),
):
    ctx = await build_personalized_context(user_id, feature_type="assessment")
    master = ctx["master_profile"]
    student = ctx["student_profile"]
    skills = ctx["skills"]

    role_id = (
        payload.target_role_id
        or (master.learning_preferences.target_career_role if master else None)
        or (student.target_role_id if student else None)
        or "ai-ml-engineer"
    )
    role = await repo.get_role_by_id(role_id)
    if role is None:
        all_roles = await repo.get_all_roles()
        role = next(
            (r for r in all_roles if r.role_name.lower() == role_id.lower()),
            all_roles[0] if all_roles else None,
        )
    if role is None:
        raise HTTPException(status_code=404, detail="Target role not found.")

    focus = list(payload.focus_skills)
    if not focus and master:
        focus = [s.skill_name for s in master.technical_skills[:5]]
    if not focus:
        focus = [r.name for r in role.required_skills[:5]]

    prior_score = None
    if payload.previous_assessment_id:
        prev = await repo.get_assessment(payload.previous_assessment_id)
        if prev and prev.get("user_id") == user_id and prev.get("submitted"):
            prior_score = prev.get("overall_score")
    elif ctx["assessments"]:
        submitted_prev = next((a for a in ctx["assessments"] if a.submitted and a.overall_score is not None), None)
        if submitted_prev:
            prior_score = submitted_prev.overall_score

    exp_level = master.personal_and_academic.experience_level if master else student.experience_level
    questions_internal, ai_mode, ai_note = await assessment_engine.generate_adaptive_questions(
        personalized_context_json=ctx["prompt_context_json"],
        target_role_name=role.role_name,
        skills_to_test=focus,
        experience_level=exp_level,
        num_questions=payload.num_questions,
        prior_score=prior_score,
    )

    assessment_id = repo.new_id("asmt")
    skills_tested = list(dict.fromkeys(q.skill for q in questions_internal))
    now = utc_now_iso()

    doc = {
        "assessment_id": assessment_id,
        "user_id": user_id,
        "target_role_id": role.role_id,
        "target_role_name": role.role_name,
        "experience_level": exp_level,
        "skills_tested": skills_tested,
        "timer_minutes": payload.timer_minutes,
        "ai_mode": ai_mode,
        "ai_note": ai_note,
        "questions": [q.model_dump() for q in questions_internal],
        "submitted": False,
        "overall_score": None,
        "created_at": now,
        "submitted_at": None,
    }
    await repo.save_assessment(doc)

    public_qs = [
        AssessmentQuestionPublic(
            question_id=q.question_id,
            skill=q.skill,
            question_type=q.question_type,
            difficulty=q.difficulty,
            question=q.question,
            options=q.options,
        )
        for q in questions_internal
    ]
    return AssessmentGenerateResponse(
        assessment_id=assessment_id,
        user_id=user_id,
        target_role_id=role.role_id,
        target_role_name=role.role_name,
        experience_level=exp_level,
        skills_tested=skills_tested,
        timer_minutes=payload.timer_minutes,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        questions=public_qs,
    )


@router.post("/submit", response_model=AssessmentSubmitResponse)
async def submit_assessment(
    payload: AssessmentSubmitRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    doc = await repo.get_assessment(payload.assessment_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    if doc["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="You do not own this assessment.")

    submitted_map = {a.question_id: a.answer for a in payload.answers}
    overall_score, correct_count, results, per_skill_pct = (
        assessment_engine.evaluate_assessment_submission(doc["questions"], submitted_map)
    )

    now = utc_now_iso()
    doc["submitted"] = True
    doc["overall_score"] = overall_score
    doc["per_skill_pct"] = per_skill_pct
    doc["submitted_at"] = now
    await repo.save_assessment(doc)

    before_skills = await repo.get_user_skills(user_id)
    role = await repo.get_role_by_id(doc["target_role_id"])
    prev_readiness = career_matcher.calculate_role_readiness(before_skills, role) if role else 0.0

    by_norm = {s.normalized_name: s for s in before_skills}
    verified_summary = []
    for sk, pct in per_skill_pct.items():
        canon = normalize_skill_name(sk) or sk
        norm = canon.lower()
        est_prof = round(max(1.0, min(5.0, 1.2 + (pct / 100.0) * 3.8)), 1)
        ev = SkillEvidenceItem(
            source="Assessment verified",
            description=f"Scored {pct}% on adaptive diagnostic assessment for {doc['target_role_name']}.",
            strength="strong" if pct >= 75 else ("moderate" if pct >= 50 else "weak"),
            confidence_contribution=88,
        )
        merged = merge_skill_record(
            by_norm.get(norm),
            canon,
            ev,
            proficiency_hint=est_prof,
            assessment_score=pct,
        )
        merged.demonstrated_proficiency = est_prof
        by_norm[norm] = merged
        verified_summary.append(
            {
                "skill": canon,
                "estimated_proficiency": merged.proficiency,
                "confidence": merged.confidence,
                "assessment_score": pct,
                "verification_status": merged.verification_status,
            }
        )

    updated_skills = await repo.save_user_skills(user_id, list(by_norm.values()))
    new_readiness = career_matcher.calculate_role_readiness(updated_skills, role) if role else 0.0

    # Sync confidence update back into Master Profile gently
    master = await repo.get_master_profile(user_id)
    if master is not None:
        updated_master_skills = list(master.technical_skills)
        existing_lower = {m.skill_name.lower(): idx for idx, m in enumerate(updated_master_skills)}
        for sk, pct in per_skill_pct.items():
            conf_lvl = "High" if pct >= 75 else ("Medium" if pct >= 50 else "Low")
            est_p = round(max(1.0, min(5.0, 1.2 + (pct / 100.0) * 3.8)), 1)
            if sk.lower() in existing_lower:
                idx = existing_lower[sk.lower()]
                cur = updated_master_skills[idx]
                updated_master_skills[idx] = cur.model_copy(
                    update={
                        "confidence_level": conf_lvl,
                        "estimated_proficiency": est_p,
                        "evidence_description": f"{cur.evidence_description} (Assessment: {pct}%)",
                    }
                )
        master.technical_skills = updated_master_skills
        master.updated_at = now
        await repo.save_master_profile(master)

    # Adapt pending future roadmap tasks based on assessment outcome (never alters completed tasks)
    adjusted_counts = {}
    roadmap = await repo.get_roadmap(user_id)
    if roadmap is not None:
        adjusted_roadmap, adj_count, _ = adaptive_learning._adapt_roadmap_from_skills(
            updated_skills, roadmap
        )
        if adj_count > 0:
            await repo.save_roadmap(adjusted_roadmap)
            for sk in per_skill_pct:
                adjusted_counts[sk] = adj_count

    await repo.log_progress_event(
        user_id=user_id,
        event_type="assessment",
        reason=f"Completed {doc['target_role_name']} assessment ({overall_score}%)",
        previous_readiness=prev_readiness,
        new_readiness=new_readiness,
        hours_logged=0.5,
        skills_affected=list(per_skill_pct.keys()),
    )

    recs = assessment_engine.build_adaptive_recommendations(per_skill_pct, adjusted_counts)
    return AssessmentSubmitResponse(
        assessment_id=doc["assessment_id"],
        user_id=user_id,
        target_role_id=doc["target_role_id"],
        overall_score=overall_score,
        correct_count=correct_count,
        total_questions=len(results),
        question_results=results,
        verified_skill_profile=verified_summary,
        adaptive_recommendations=recs,
    )


@router.get("/history", response_model=list[AssessmentHistoryItem])
async def get_assessment_history(
    user_id: str = Depends(require_completed_onboarding),
):
    return await repo.get_user_assessments(user_id, limit=25)
