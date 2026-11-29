"""Personalized AI Career Chatbot routes grounded in Master User Profile."""

from fastapi import APIRouter, Depends

from app.database import repository as repo
from app.schemas.models import ChatMessageItem, ChatRequest, ChatResponse, utc_now_iso
from app.services import career_chatbot
from app.services.personalization_service import build_personalized_context
from app.utils.auth import require_completed_onboarding

router = APIRouter(prefix="/chat", tags=["AI Career Chatbot"])


@router.get("/history", response_model=list[ChatMessageItem])
async def get_chat_history(
    user_id: str = Depends(require_completed_onboarding),
):
    return await repo.get_chat_history(user_id, limit=30)


@router.post("", response_model=ChatResponse)
async def ask_career_chatbot(
    payload: ChatRequest,
    user_id: str = Depends(require_completed_onboarding),
):
    ctx = await build_personalized_context(user_id, feature_type="chatbot")
    prior_history = await repo.get_chat_history(user_id, limit=20)

    user_msg = ChatMessageItem(
        id=repo.new_id("cmsg"),
        role="user",
        content=payload.message.strip(),
        created_at=utc_now_iso(),
    )
    await repo.append_chat_message(user_id, user_msg)

    ai_res, ai_mode, ai_note = await career_chatbot.answer_career_question(
        personalized_ctx=ctx,
        history_items=prior_history,
        user_message=payload.message.strip(),
    )

    assistant_msg = ChatMessageItem(
        id=repo.new_id("cmsg"),
        role="assistant",
        content=ai_res.reply,
        referenced_profile_facts=ai_res.referenced_profile_facts,
        suggested_followups=ai_res.suggested_followups,
        created_at=utc_now_iso(),
    )
    await repo.append_chat_message(user_id, assistant_msg)

    updated_history = await repo.get_chat_history(user_id, limit=30)
    return ChatResponse(
        user_id=user_id,
        ai_mode=ai_mode,  # type: ignore[arg-type]
        ai_note=ai_note,
        reply_message=assistant_msg,
        history=updated_history,
    )
