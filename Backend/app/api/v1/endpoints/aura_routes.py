from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Body, Depends, File, Form, Header, HTTPException, Query, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.chat import (
    ActionConfirmRequest,
    ActionConfirmResponse,
    ChatConversationDetailResponse,
    ChatConversationResponse,
    ChatMessagePairResponse,
    ChatMessageResponse,
    ConversationStartRequest,
    ConversationStartResponse,
    ConversationMessageRequest,
    ConversationMessageResponse,
    ConversationEndRequest,
    ConversationEndResponse,
)
from app.services.aura_service import aura_service

router = APIRouter()


class AuraChatRequest(BaseModel):
    content: Optional[str] = None
    message: Optional[str] = None
    conversation_id: Optional[str] = Field(None, alias="conversationId")
    language: Optional[str] = None

    model_config = {
        "populate_by_name": True,
        "extra": "ignore",
    }

    def get_text(self) -> str:
        text = self.content or self.message or ""
        return text.strip()


class AuraSpeakRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: Optional[str] = "en_US"


@router.post(
    "/chat",
    response_model=ChatMessagePairResponse,
    summary="Aura Central Chat",
    description="Processes user input via Groq LLM tool calling, deterministic safety guardrails, and two-phase action pipeline.",
)
def aura_chat(
    payload: AuraChatRequest,
    background_tasks: BackgroundTasks,
    x_require_live_llm: bool = Header(False, alias="X-Require-Live-LLM"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.get_text()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message content cannot be empty.",
        )
    return aura_service.process_chat(
        db=db,
        user_id=current_user.id,
        content=text,
        conversation_id=payload.conversation_id,
        require_live_llm=x_require_live_llm,
        background_tasks=background_tasks,
        language=payload.language,
    )


@router.post(
    "/conversation/start",
    response_model=ConversationStartResponse,
    summary="Start Continuous Bilingual Conversation",
    description="Starts or attaches to a continuous conversational session for uninterrupted Telugu/English interaction.",
)
def aura_start_conversation(
    payload: Optional[ConversationStartRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lang = payload.language if payload else None
    title = payload.title if payload else None
    mode = payload.mode if payload else "continuous"
    return aura_service.start_conversation(
        db=db,
        user_id=current_user.id,
        language=lang,
        title=title,
        mode=mode,
    )


@router.post(
    "/conversation/message",
    response_model=ConversationMessageResponse,
    summary="Send Message In Continuous Conversation",
    description="Processes continuous bilingual conversation turns with live context, language detection, and explicit end detection.",
)
def aura_conversation_message(
    payload: ConversationMessageRequest,
    background_tasks: BackgroundTasks,
    x_require_live_llm: bool = Header(False, alias="X-Require-Live-LLM"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.get_text()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message content cannot be empty.",
        )
    session_id = payload.session_id or payload.conversation_id
    return aura_service.process_conversation_message(
        db=db,
        user_id=current_user.id,
        session_id=session_id,
        content=text,
        language=payload.language,
        is_interruption=bool(payload.is_interruption),
        background_tasks=background_tasks,
        require_live_llm=x_require_live_llm,
    )


@router.post(
    "/conversation/end",
    response_model=ConversationEndResponse,
    summary="Explicitly End Continuous Conversation",
    description="Gracefully terminates the continuous session, deactivates active audio listening, and returns farewell.",
)
def aura_end_conversation(
    payload: Optional[ConversationEndRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session_id = payload.session_id or payload.conversation_id if payload else None
    reason = payload.reason if payload else None
    language = payload.language if payload else None
    return aura_service.end_conversation(
        db=db,
        user_id=current_user.id,
        session_id=session_id,
        reason=reason,
        language=language,
    )


@router.get(
    "/conversation/{session_id}",
    response_model=ChatConversationDetailResponse,
    summary="Get Continuous Conversation Session",
    description="Retrieves session state and message history for an active continuous conversation session.",
)
def aura_get_conversation_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return aura_service.get_conversation(db=db, user_id=current_user.id, conversation_id=session_id)


@router.post(
    "/voice/transcribe",
    summary="Aura Speech-to-Text (Groq Whisper / Sarvam Saaras)",
    description="Transcribes microphone audio using Groq Whisper or Sarvam Saaras with automatic Telugu/English detection.",
)
@router.post(
    "/stt",
    summary="Aura STT Endpoint",
    description="Alias for speech-to-text audio transcription.",
)
async def aura_voice_transcribe(
    file: UploadFile = File(...),
    language: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty audio file provided.",
        )
    return aura_service.transcribe_voice(
        audio_bytes=audio_bytes,
        filename=file.filename or "recording.wav",
        language=language,
    )


@router.post(
    "/voice/speak",
    summary="Aura Text-to-Speech (Sarvam Neha / Piper)",
    description="Generates spoken audio for Aura responses using Sarvam Bulbul v3 Neha voice or Piper fallback.",
)
@router.post(
    "/tts",
    summary="Aura TTS Endpoint",
    description="Alias for text-to-speech audio synthesis.",
)
def aura_voice_speak(
    payload: AuraSpeakRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    audio_bytes, engine_used = aura_service.generate_speech_with_engine(
        text=payload.text,
        language=payload.language or "te-IN",
    )
    return Response(
        content=audio_bytes,
        media_type="audio/wav",
        headers={"X-TTS-Engine": engine_used},
    )


@router.get(
    "/conversations",
    response_model=List[ChatConversationResponse],
    summary="List Aura Conversations",
    description="Lists all active conversational sessions for the authenticated elder.",
)
def aura_list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return aura_service.list_conversations(db=db, user_id=current_user.id)


@router.get(
    "/conversations/{id}",
    response_model=ChatConversationDetailResponse,
    summary="Get Aura Conversation Detail",
    description="Retrieves message history for a specific conversation session.",
)
def aura_get_conversation(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return aura_service.get_conversation(db=db, user_id=current_user.id, conversation_id=id)


@router.get(
    "/conversations/{id}/messages",
    response_model=List[ChatMessageResponse],
    summary="List Aura Conversation Messages",
    description="Retrieves ordered messages for a specific conversation session.",
)
def aura_get_messages(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return aura_service.get_messages(db=db, user_id=current_user.id, conversation_id=id)


@router.post(
    "/conversations/{id}/messages",
    response_model=ChatMessagePairResponse,
    summary="Send Message In Specific Aura Conversation",
    description="Appends user message to specified conversation and receives Aura's response.",
)
def aura_send_message_in_conv(
    id: str,
    payload: AuraChatRequest,
    background_tasks: BackgroundTasks,
    x_require_live_llm: bool = Header(False, alias="X-Require-Live-LLM"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.get_text()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message content cannot be empty.",
        )
    return aura_service.process_chat(
        db=db,
        user_id=current_user.id,
        content=text,
        conversation_id=id,
        require_live_llm=x_require_live_llm,
        background_tasks=background_tasks,
        language=payload.language,
    )


@router.post(
    "/messages/{message_id}/confirm-draft",
    summary="Confirm Draft from Message",
    description="Confirms pending action associated with the specific chat message.",
)
def aura_confirm_message_draft(
    message_id: str,
    payload: Optional[ActionConfirmRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.chat_service import chat_service
    return chat_service.confirm_message_draft(
        db=db,
        message_id=message_id,
        user_id=current_user.id,
        updates=payload.updates if payload else None,
    )


@router.delete(
    "/conversations/{id}",
    summary="Deactivate Aura Conversation",
    description="Soft-deletes an active chat conversation session.",
)
def aura_delete_conversation(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    aura_service.delete_conversation(db=db, user_id=current_user.id, conversation_id=id)
    return {"success": True, "message": "Conversation deactivated successfully."}


@router.post(
    "/actions/{action_id}/confirm",
    response_model=ActionConfirmResponse,
    summary="Confirm Proposed Health Action",
    description="Explicitly confirms and executes a proposed pending action (symptom, medication, appointment, etc.).",
)
def aura_confirm_action(
    action_id: str,
    payload: Optional[ActionConfirmRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return aura_service.confirm_action(
        db=db,
        user_id=current_user.id,
        action_id=action_id,
        updates=payload.updates if payload else None,
    )


@router.post(
    "/actions/{action_id}/cancel",
    summary="Cancel Proposed Health Action",
    description="Explicitly cancels and discards a pending action proposal.",
)
def aura_cancel_action(
    action_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return aura_service.cancel_action(db=db, user_id=current_user.id, action_id=action_id)
