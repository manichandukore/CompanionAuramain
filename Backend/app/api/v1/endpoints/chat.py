from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Body, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.chat import (
    ActionConfirmRequest,
    ActionConfirmResponse,
    ChatConversationDetailResponse,
    ChatConversationResponse,
    ChatMessageCreateRequest,
    ChatMessagePairResponse,
    ChatMessageResponse,
)
from app.services.chat_service import chat_service

router = APIRouter(tags=["Aura AI Assistant"])


# -----------------------------------------------------------------------------
# Canonical Chat & Action Endpoints
# -----------------------------------------------------------------------------


@router.post(
    "/chat/messages",
    response_model=ChatMessagePairResponse,
    summary="Send Message to Aura AI",
    description=(
        "Processes elder query through deterministic emergency screening, prompt injection filters, "
        "and conversational reasoning. If an action (symptom, appointment) is proposed, creates a "
        "time-limited PendingAction requiring explicit user confirmation before writing to the database."
    ),
)
def send_chat_message(
    payload: ChatMessageCreateRequest,
    background_tasks: BackgroundTasks,
    x_require_live_llm: bool = Header(False, alias="X-Require-Live-LLM"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.send_message(
        db=db,
        user_id=current_user.id,
        content=payload.content,
        conversation_id=payload.conversation_id,
        require_live_llm=x_require_live_llm,
        background_tasks=background_tasks,
        language=payload.language,
    )


@router.get(
    "/chat/conversations",
    response_model=List[ChatConversationResponse],
    summary="List Active Chat Conversations",
    description="Retrieve all active chat conversations for the authenticated elder.",
)
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.list_conversations(db=db, user_id=current_user.id)


@router.get(
    "/chat/conversations/{id}",
    response_model=ChatConversationDetailResponse,
    summary="Get Conversation Details and Messages",
    description="Fetch a conversation session and all historical messages.",
)
def get_conversation(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.get_conversation(db=db, conversation_id=id, user_id=current_user.id)


@router.delete(
    "/chat/conversations/{id}",
    summary="Delete / Deactivate Conversation",
    description="Soft-deletes an active chat conversation session.",
)
def delete_conversation(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat_service.delete_conversation(db=db, conversation_id=id, user_id=current_user.id)
    return {"success": True, "message": "Conversation deactivated successfully."}


@router.post(
    "/chat/actions/{id}/confirm",
    response_model=ActionConfirmResponse,
    summary="Confirm Proposed Database Action",
    description=(
        "Explicitly confirms and executes a proposed pending action (symptom, appointment). "
        "Enforces user isolation, 15-minute expiration checks, and prevents duplicate execution."
    ),
)
def confirm_action(
    id: str,
    payload: Optional[ActionConfirmRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.confirm_action(
        db=db,
        action_id=id,
        user_id=current_user.id,
        updates=payload.updates if payload else None,
    )


@router.post(
    "/chat/actions/{id}/cancel",
    summary="Cancel / Discard Proposed Action",
    description="Explicitly cancels and marks a pending action proposal as discarded.",
)
def cancel_action(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.cancel_action(db=db, action_id=id, user_id=current_user.id)


# -----------------------------------------------------------------------------
# Frontend Compatibility Endpoints (/api/v1/aura/...)
# -----------------------------------------------------------------------------


@router.get(
    "/aura/conversations",
    response_model=List[ChatConversationResponse],
    summary="Frontend Alias: List Conversations",
    include_in_schema=False,
)
def aura_get_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.list_conversations(db=db, user_id=current_user.id)


@router.get(
    "/aura/conversations/{id}/messages",
    response_model=List[ChatMessageResponse],
    summary="Frontend Alias: Get Messages",
    include_in_schema=False,
)
def aura_get_messages(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.get_messages(db=db, conversation_id=id, user_id=current_user.id)


@router.post(
    "/aura/conversations/{id}/messages",
    response_model=ChatMessagePairResponse,
    summary="Frontend Alias: Send Message",
    include_in_schema=False,
)
def aura_send_message(
    id: str,
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = payload.get("content", "").strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message content cannot be empty.",
        )
    return chat_service.send_message(
        db=db,
        user_id=current_user.id,
        content=content,
        conversation_id=id,
        background_tasks=background_tasks,
        language=payload.get("language"),
    )


@router.post(
    "/aura/messages/{id}/confirm-draft",
    summary="Frontend Alias: Confirm Draft Action",
    include_in_schema=False,
)
def aura_confirm_draft(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.confirm_message_draft(db=db, message_id=id, user_id=current_user.id)

