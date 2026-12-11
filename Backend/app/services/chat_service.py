from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.aura import Conversation, Message, PendingAction
from app.repositories.chat_repository import (
    conversation_repository,
    message_repository,
    pending_action_repository,
)
from app.schemas.chat import (
    ChatMessageResponse,
    ChatMessagePairResponse,
    ChatConversationResponse,
    ChatConversationDetailResponse,
    PendingActionResponse,
    ActionConfirmResponse,
    ReportExplanationResponse,
    StructuredDraft,
)
from app.schemas.symptom import SymptomCreateRequest
from app.schemas.appointment import AppointmentCreateRequest
from app.services.symptom_service import symptom_service
from app.services.appointment_service import appointment_service
from app.agents.aura import aura_agent, confirmation_manager
from app.services.aura.fixtures import explain_medical_report


class ChatService:
    """
    Service managing conversational AI sessions, message histories, and the
    9-step two-phase action pipeline for Senior Sathi.
    """

    def list_conversations(
        self, db: Session, user_id: str
    ) -> List[ChatConversationResponse]:
        conversations = conversation_repository.list_by_user(db, user_id=user_id)
        return [
            ChatConversationResponse(
                id=c.id,
                title=c.title,
                last_message_snippet=c.last_message_snippet or "",
                updated_at=c.updated_at,
                created_at=c.created_at,
            )
            for c in conversations
        ]

    def get_conversation(
        self, db: Session, conversation_id: str, user_id: str
    ) -> ChatConversationDetailResponse:
        conv = conversation_repository.get_by_id_and_user(db, conversation_id, user_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied.",
            )

        messages = message_repository.list_by_conversation(db, conversation_id)
        msg_responses = [
            ChatMessageResponse(
                id=m.id,
                conversation_id=m.conversation_id,
                sender=m.sender,
                content=m.content,
                timestamp=m.timestamp_label,
                structured_draft=StructuredDraft(**m.structured_draft) if m.structured_draft else None,
                attachments=m.attachments,
            )
            for m in messages
        ]

        return ChatConversationDetailResponse(
            id=conv.id,
            title=conv.title,
            last_message_snippet=conv.last_message_snippet,
            updated_at=conv.updated_at,
            created_at=conv.created_at,
            messages=msg_responses,
        )

    def delete_conversation(
        self, db: Session, conversation_id: str, user_id: str
    ) -> bool:
        success = conversation_repository.deactivate(db, conversation_id, user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied.",
            )
        return True

    def get_messages(
        self, db: Session, conversation_id: str, user_id: str
    ) -> List[ChatMessageResponse]:
        conv = conversation_repository.get_by_id_and_user(db, conversation_id, user_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied.",
            )
        messages = message_repository.list_by_conversation(db, conversation_id)
        return [
            ChatMessageResponse(
                id=m.id,
                conversation_id=m.conversation_id,
                sender=m.sender,
                content=m.content,
                timestamp=m.timestamp_label,
                structured_draft=StructuredDraft(**m.structured_draft) if m.structured_draft else None,
                attachments=m.attachments,
            )
            for m in messages
        ]

    def send_message(
        self,
        db: Session,
        user_id: str,
        content: str,
        conversation_id: Optional[str] = None,
        require_live_llm: bool = False,
        background_tasks: Optional[Any] = None,
        language: Optional[str] = None,
    ) -> ChatMessagePairResponse:
        return aura_agent.process_message(
            db=db,
            user_id=user_id,
            content=content,
            conversation_id=conversation_id,
            require_live_llm=require_live_llm,
            background_tasks=background_tasks,
            language=language,
        )

    def confirm_action(
        self,
        db: Session,
        action_id: str,
        user_id: str,
        updates: Optional[Dict[str, Any]] = None,
    ) -> ActionConfirmResponse:
        return confirmation_manager.confirm_action(
            db=db,
            action_id=action_id,
            user_id=user_id,
            updates=updates,
        )

    def cancel_action(
        self, db: Session, action_id: str, user_id: str
    ) -> Dict[str, Any]:
        return confirmation_manager.cancel_action(db=db, action_id=action_id, user_id=user_id)

    def confirm_message_draft(
        self,
        db: Session,
        message_id: str,
        user_id: str,
        updates: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Frontend compatibility alias:
        POST /api/v1/aura/messages/{id}/confirm-draft
        Executes confirmation and returns the saved entity record.
        """
        action = pending_action_repository.get_by_message_id_and_user(db, message_id, user_id)
        if not action:
            # Check message existence
            msg = message_repository.get(db, message_id)
            if not msg:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Message not found.",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No pending draft associated with this message.",
            )

        res = self.confirm_action(db, action.id, user_id, updates=updates)
        return res.saved_record

    def explain_report(
        self, db: Session, report_id: str, user_id: str
    ) -> ReportExplanationResponse:
        explanation = explain_medical_report(report_id, user_id, db)
        return ReportExplanationResponse(**explanation)


chat_service = ChatService()

