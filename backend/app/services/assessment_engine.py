"""Adaptive Skill Assessment Engine driven by Master User Profile & personalized context."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from app.prompts import templates
from app.schemas.models import (
    AdaptiveRecommendation,
    AssessmentQuestionInternal,
    AssessmentQuestionsAI,
    ExperienceLevel,
    QuestionEvaluationResult,
)
from app.services.gemini_service import gemini_service
from app.utils.skills_normalizer import normalize_skill_name

logger = logging.getLogger("skilllens.assessment_engine")


def _build_fallback_questions(
    skills_to_test: List[str],
    experience_level: ExperienceLevel,
    num_questions: int,
    role_name: str,
) -> List[AssessmentQuestionInternal]:
    """Deterministic fallback MCQs grounded in requested skills & level."""
    diff = (
        "beginner"
        if experience_level == "Beginner"
        else ("advanced" if experience_level == "Advanced" else "intermediate")
    )
    q_types = [
        "Programming Fundamentals",
        "Conceptual",
        "Code Output",
        "Problem Solving",
        "Practical Application",
    ]
    questions: List[AssessmentQuestionInternal] = []
    for i in range(num_questions):
        sk = skills_to_test[i % len(skills_to_test)]
        qt = q_types[i % len(q_types)]
        sk_l = sk.lower()
        if "python" in sk_l:
            opts = [
                "Use virtual environments, clear typing, and modular functions with unit tests",
                "Store all code and secrets in one global notebook script",
                "Catch Exception silently with bare except: pass everywhere",
                "Avoid version control and duplicate files manually",
            ]
            correct = opts[0]
            q_text = f"In a {role_name} project using Python ({diff}), which engineering practice best ensures maintainability and reproducible dependencies?"
            expl = "Virtual environments isolate dependencies while modular typed functions with tests catch regressions early."
        elif "sql" in sk_l or "database" in sk_l:
            opts = [
                "Use parameterized queries and index frequently filtered foreign/lookup columns",
                "Concatenate raw user input directly into SQL strings",
                "Duplicate identical master tables for every query endpoint",
                "Fetch entire un-filtered tables into Python memory before filtering",
            ]
            correct = opts[0]
            q_text = f"When optimizing relational queries in {sk} for {role_name}, what prevents SQL injection while improving query performance?"
            expl = "Parameterized queries prevent injection attacks and appropriate B-tree indexes eliminate full table scans."
        elif "react" in sk_l or "javascript" in sk_l or "typescript" in sk_l:
            opts = [
                "Keep derived state computed during render and clean up side-effect subscriptions in useEffect",
                "Mutate React state arrays in place without calling the state setter",
                "Store JWT secrets inside client-side public environment configs",
                "Trigger infinite re-renders by updating state unconditionally inside render",
            ]
            correct = opts[0]
            q_text = f"Which pattern reflects clean component state & effect handling in {sk}?"
            expl = "Computing derived values cleanly and returning cleanup callbacks in effects prevents stale subscriptions and redundant renders."
        else:
            opts = [
                f"Break {sk} workflows into verifiable stages with input validation and automated checks",
                f"Skip validation and rely purely on manual ad-hoc verification in {sk}",
                f"Hardcode environment-specific URLs and keys inside application source code",
                f"Deploy changes to production without testing edge cases or failure states",
            ]
            correct = opts[0]
            q_text = f"In applied {role_name} work involving {sk} ({qt}), which approach minimizes failure risk?"
            expl = f"Validating inputs, isolating secrets, and verifying {sk} stages systematically prevents silent runtime failures."

        questions.append(
            AssessmentQuestionInternal(
                question_id=f"q{i + 1}",
                skill=sk,
                question_type=qt,  # type: ignore[arg-type]
                difficulty=diff,  # type: ignore[arg-type]
                question=q_text,
                options=opts,
                correct_answer=correct,
                explanation=expl,
            )
        )
    return questions


async def generate_adaptive_questions(
    personalized_context_json: str,
    target_role_name: str,
    skills_to_test: List[str],
    experience_level: ExperienceLevel,
    num_questions: int,
    prior_score: Optional[float] = None,
) -> Tuple[List[AssessmentQuestionInternal], str, Optional[str]]:
    clean_skills = list(dict.fromkeys(normalize_skill_name(s) or s for s in skills_to_test if s.strip())) or ["Python", "SQL", "Git"]
    if prior_score is not None:
        if prior_score >= 80:
            difficulty_guidance = f"Student scored {prior_score}% recently; escalate mostly to intermediate/advanced scenario & code-tracing problems."
        elif prior_score < 55:
            difficulty_guidance = f"Student scored {prior_score}% recently; calibrate toward foundational/intermediate concepts with clear stepping stones."
        else:
            difficulty_guidance = f"Student scored {prior_score}% recently; mix intermediate practical application with targeted conceptual checks."
    else:
        difficulty_guidance = f"Calibrate to {experience_level} baseline based directly on Master Profile projects and skills."

    if not gemini_service.is_configured():
        return (
            _build_fallback_questions(clean_skills, experience_level, num_questions, target_role_name),
            "demo_fallback",
            "GEMINI_API_KEY not configured: generated deterministic Master-Profile-aligned assessment.",
        )

    try:
        prompt = templates.adaptive_assessment_prompt(
            personalized_context_json=personalized_context_json,
            target_role_name=target_role_name,
            skills_to_test=clean_skills[:6],
            experience_level=experience_level,
            num_questions=num_questions,
            difficulty_guidance=difficulty_guidance,
        )
        ai_out = await gemini_service.generate_structured(
            prompt, AssessmentQuestionsAI, timeout_sec=30.0, max_retries=1
        )
        valid: List[AssessmentQuestionInternal] = []
        for idx, q in enumerate(ai_out.questions[:num_questions]):
            opts = list(q.options)[:4]
            if len(opts) != 4:
                continue
            correct = q.correct_answer if q.correct_answer in opts else opts[0]
            valid.append(
                q.model_copy(
                    update={
                        "question_id": f"q{idx + 1}",
                        "skill": normalize_skill_name(q.skill) or q.skill,
                        "correct_answer": correct,
                    }
                )
            )
        if len(valid) < min(5, num_questions):
            raise ValueError("Insufficient valid MCQs returned by Gemini.")
        return valid, "gemini", None
    except Exception as exc:
        logger.warning("Assessment generation Gemini fallback (%s)", type(exc).__name__)
        return (
            _build_fallback_questions(clean_skills, experience_level, num_questions, target_role_name),
            "demo_fallback",
            f"Gemini unavailable ({type(exc).__name__}); using deterministic question bank.",
        )


def evaluate_assessment_submission(
    stored_questions: List[Dict[str, Any]],
    submitted_answers: Dict[str, str],
) -> Tuple[float, int, List[QuestionEvaluationResult], Dict[str, float]]:
    """Evaluate submitted objective answers deterministically on the backend."""
    results: List[QuestionEvaluationResult] = []
    skill_totals: Dict[str, List[float]] = {}
    correct_count = 0

    for q in stored_questions:
        qid = q["question_id"]
        user_ans = (submitted_answers.get(qid) or "").strip()
        correct_ans = q["correct_answer"].strip()
        is_correct = bool(user_ans) and user_ans == correct_ans
        score = 100.0 if is_correct else 0.0
        if is_correct:
            correct_count += 1
        sk = normalize_skill_name(q["skill"]) or q["skill"]
        skill_totals.setdefault(sk, []).append(score)
        results.append(
            QuestionEvaluationResult(
                question_id=qid,
                skill=sk,
                difficulty=q.get("difficulty", "intermediate"),
                question_type=q.get("question_type", "Conceptual"),
                question=q["question"],
                user_answer=user_ans or "Not answered",
                is_correct=is_correct,
                score=score,
                correct_answer=correct_ans,
                explanation=q.get("explanation", ""),
            )
        )

    overall_score = round((correct_count / max(1, len(stored_questions))) * 100.0, 1)
    per_skill_pct = {
        sk: round(sum(vals) / len(vals), 1) for sk, vals in skill_totals.items()
    }
    return overall_score, correct_count, results, per_skill_pct


def build_adaptive_recommendations(
    per_skill_pct: Dict[str, float],
    adjusted_counts_by_skill: Dict[str, int],
) -> List[AdaptiveRecommendation]:
    out: List[AdaptiveRecommendation] = []
    for sk, pct in per_skill_pct.items():
        if pct < 40:
            tier = "foundational"
            rec = f"Revisit core {sk} fundamentals and complete guided syntax/logic exercises before building open projects."
        elif pct < 60:
            tier = "guided"
            rec = f"Practice structured {sk} problem sets to strengthen debugging and edge-case reasoning."
        elif pct < 80:
            tier = "intermediate"
            rec = f"Solid working grasp of {sk}; solidify proficiency with an applied backend/API or analytics deliverable."
        else:
            tier = "advanced"
            rec = f"Strong demonstrated mastery in {sk}; accelerate straight to system design and production capstone work."

        adj = adjusted_counts_by_skill.get(sk, 0)
        out.append(
            AdaptiveRecommendation(
                skill=sk,
                score_pct=pct,
                tier=tier,  # type: ignore[arg-type]
                recommendation=rec,
                roadmap_adjusted=adj > 0,
                adjusted_tasks_count=adj,
            )
        )
    return out
