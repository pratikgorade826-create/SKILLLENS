"""Personalized AI Career Chatbot powered by the authenticated user's Master Profile."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from app.prompts import templates
from app.schemas.models import ChatAssistantAI, ChatMessageItem
from app.services.gemini_service import gemini_service

logger = logging.getLogger("skilllens.career_chatbot")


def _fallback_chat_reply(
    personalized_ctx: Dict[str, Any],
    user_message: str,
) -> ChatAssistantAI:
    master = personalized_ctx.get("master_profile")
    roadmap = personalized_ctx.get("roadmap")
    assessments = personalized_ctx.get("assessments", [])
    skills = personalized_ctx.get("skills", [])
    github_rec = personalized_ctx.get("github_record")
    compact = personalized_ctx.get("compact_context", {})

    q_lower = user_message.lower()
    name = master.personal_and_academic.full_name if master else "Learner"
    top_skills = [s.skill_name for s in master.technical_skills[:6]] if master else [s.name for s in skills[:6]]
    gaps = master.career_assessment.skill_gaps[:4] if master else []
    projects = [p.project_name for p in master.project_portfolio[:4]] if master else []
    target_role = (
        master.learning_preferences.target_career_role
        if master and master.learning_preferences.target_career_role
        else (compact.get("target_role_id") or "your target role")
    )
    hours = master.learning_preferences.weekly_learning_hours if master else 10
    pending_tasks = compact.get("roadmap_status", {}).get("next_pending_tasks", [])

    facts: List[str] = [
        f"Target Role: {target_role} ({hours} hrs/week)",
        f"Top Recorded Skills: {', '.join(top_skills) or 'None recorded'}",
    ]
    if projects:
        facts.append(f"Portfolio Projects: {', '.join(projects)}")
    if assessments:
        latest = assessments[0]
        if latest.overall_score is not None:
            facts.append(f"Latest Assessment: {latest.target_role_name} ({latest.overall_score}%)")

    if "github" in q_lower or "portfolio" in q_lower or "project" in q_lower:
        gh_user = github_rec["github_username"] if github_rec else "your profile"
        reply = (
            f"Hi {name}, inspecting your Master Profile and GitHub (@{gh_user}): "
            f"your portfolio currently includes {', '.join(projects) if projects else 'early-stage repositories'}. "
            f"With your target track **{target_role}**, prioritize building or polishing a project targeting "
            f"{', '.join(gaps[:2]) if gaps else 'end-to-end API testing and deployment'}."
        )
    elif "week" in q_lower or "study" in q_lower or "roadmap" in q_lower or "progress" in q_lower:
        if pending_tasks:
            nxt = pending_tasks[0]
            reply = (
                f"With your {hours} hrs/week schedule for **{target_role}**, your next highest-leverage step in "
                f"Week {nxt['week']} is **{nxt['title']}** (focusing on `{nxt['skill']}`). "
                f"Completed {compact['roadmap_status']['completed_count']} roadmap task(s) so far."
            )
        else:
            reply = (
                f"Generate a 4, 8, or 12-week roadmap tailored to **{target_role}** ({hours} hrs/week) "
                f"to address {', '.join(gaps[:3]) or 'your priority gaps'}."
            )
    elif "resume" in q_lower:
        reply = (
            f"Based on your uploaded resume ({compact.get('resume_filename') or 'on file'}) and Master Profile v"
            f"{compact.get('master_profile_version', 1)}, your strongest area is "
            f"**{master.career_assessment.strongest_area if master else 'core development'}**. "
            f"Ensure every major project quantifies impact and links cleanly to public GitHub code with READMEs."
        )
    else:
        reply = (
            f"Based on your Master Profile targeting **{target_role}** ({hours}h/week), "
            f"your active skills include {', '.join(top_skills[:4]) or 'core foundations'}. "
            f"Focus next on closing {', '.join(gaps[:3]) if gaps else 'assessment-verified practical benchmarks'} "
            f"and shipping verifiable milestones on GitHub."
        )

    return ChatAssistantAI(
        reply=reply,
        referenced_profile_facts=facts[:4],
        suggested_followups=[
            f"Which skill gap should I close first for {target_role}?",
            "How can I strengthen my GitHub projects before applying?",
            "What should I study this week?",
        ],
    )


async def answer_career_question(
    personalized_ctx: Dict[str, Any],
    history_items: List[ChatMessageItem],
    user_message: str,
) -> Tuple[ChatAssistantAI, str, Optional[str]]:
    if not gemini_service.is_configured():
        return (
            _fallback_chat_reply(personalized_ctx, user_message),
            "demo_fallback",
            "GEMINI_API_KEY not configured: responding using deterministic Master Profile grounding.",
        )

    recent_hist = [
        {"role": m.role, "content": m.content[:400]}
        for m in history_items[-8:]
    ]
    try:
        prompt = templates.career_chatbot_prompt(
            personalized_context_json=personalized_ctx["prompt_context_json"],
            conversation_history_json=json.dumps(recent_hist, indent=2),
            user_message=user_message,
        )
        ai_res = await gemini_service.generate_structured(
            prompt, ChatAssistantAI, timeout_sec=28.0, max_retries=1
        )
        return ai_res, "gemini", None
    except Exception as exc:
        logger.warning("Career chatbot Gemini fallback (%s)", type(exc).__name__)
        return (
            _fallback_chat_reply(personalized_ctx, user_message),
            "demo_fallback",
            f"Gemini unavailable ({type(exc).__name__}); using Master Profile deterministic coach.",
        )
