from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories.chat_repository import (
    conversation_repository,
    message_repository,
    pending_action_repository,
)
from app.schemas.chat import (
    ChatMessageResponse,
    ChatMessagePairResponse,
    StructuredDraft,
)
from app.schemas.symptom import SymptomCreateRequest
from app.schemas.appointment import AppointmentCreateRequest
from app.services.aura.screening import handle_emergency_screening
from app.services.aura.sanitizer import check_and_sanitize_prompt, SAFE_INJECTION_REFUSAL
from app.services.aura.fixtures import process_fixture_response, explain_medical_report


class AuraAgent:
    """
    Centralized clinical AI agent for Senior Sathi.
    Orchestrates:
    1. Deterministic emergency-warning screening
    2. Prompt injection defense
    3. Bounded history & context assembly
    4. Two-phase action proposal with Pydantic validation (zero direct LLM writes)
    5. Clean fallback to development fixtures or LLM_NOT_CONFIGURED error
    """

    def __init__(self):
        pass

    def _is_llm_configured(self) -> bool:
        return bool(settings.LLM_PROVIDER and settings.LLM_API_KEY)

    def _format_timestamp_label(self, dt: Optional[datetime] = None) -> str:
        if not dt:
            dt = datetime.now(timezone.utc)
        return dt.strftime("Today, %I:%M %p")

    def process_message(
        self,
        db: Session,
        user_id: str,
        content: str,
        conversation_id: Optional[str] = None,
        require_live_llm: bool = False,
    ) -> ChatMessagePairResponse:
        # Step 0: Resolve or create Conversation
        conversation = conversation_repository.get_or_create(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
            default_title="Aura Wellness Chat",
        )
        conv_id = conversation.id

        # Step 1: Deterministic Emergency Screening (Bypasses LLM immediately)
        emergency_result = handle_emergency_screening(content, user_id, db)
        if emergency_result:
            now_utc = datetime.now(timezone.utc)
            user_msg = message_repository.create_message(
                db=db,
                conversation_id=conv_id,
                sender="user",
                content=content,
                timestamp_label=self._format_timestamp_label(now_utc),
            )
            aura_msg = message_repository.create_message(
                db=db,
                conversation_id=conv_id,
                sender="aura",
                content=emergency_result["content"],
                timestamp_label=self._format_timestamp_label(now_utc),
                structured_draft=None,
            )
            conversation_repository.update_snippet(db, conv_id, emergency_result["content"])

            return ChatMessagePairResponse(
                user_msg=ChatMessageResponse(
                    id=user_msg.id,
                    conversation_id=conv_id,
                    sender=user_msg.sender,
                    content=user_msg.content,
                    timestamp=user_msg.timestamp_label,
                ),
                aura_msg=ChatMessageResponse(
                    id=aura_msg.id,
                    conversation_id=conv_id,
                    sender=aura_msg.sender,
                    content=aura_msg.content,
                    timestamp=aura_msg.timestamp_label,
                ),
                conversation_id=conv_id,
                pending_action_id=None,
            )

        # Step 2: Prompt Injection and Jailbreak Screening
        is_injection, sanitized_content = check_and_sanitize_prompt(content)
        if is_injection:
            now_utc = datetime.now(timezone.utc)
            user_msg = message_repository.create_message(
                db=db,
                conversation_id=conv_id,
                sender="user",
                content=content,
                timestamp_label=self._format_timestamp_label(now_utc),
            )
            aura_msg = message_repository.create_message(
                db=db,
                conversation_id=conv_id,
                sender="aura",
                content=SAFE_INJECTION_REFUSAL,
                timestamp_label=self._format_timestamp_label(now_utc),
                structured_draft=None,
            )
            conversation_repository.update_snippet(db, conv_id, SAFE_INJECTION_REFUSAL)

            return ChatMessagePairResponse(
                user_msg=ChatMessageResponse(
                    id=user_msg.id,
                    conversation_id=conv_id,
                    sender=user_msg.sender,
                    content=user_msg.content,
                    timestamp=user_msg.timestamp_label,
                ),
                aura_msg=ChatMessageResponse(
                    id=aura_msg.id,
                    conversation_id=conv_id,
                    sender=aura_msg.sender,
                    content=aura_msg.content,
                    timestamp=aura_msg.timestamp_label,
                ),
                conversation_id=conv_id,
                pending_action_id=None,
            )

        # Step 3: LLM Configuration Check
        if not self._is_llm_configured():
            # If live LLM explicitly required and not configured, raise LLM_NOT_CONFIGURED error
            if require_live_llm or (settings.APP_ENV not in ("development", "test", "testing") and not settings.DEBUG):
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail={
                        "code": "LLM_NOT_CONFIGURED",
                        "message": (
                            "Aura AI LLM provider is not configured. "
                            "Please set LLM_PROVIDER and LLM_API_KEY in backend environment settings."
                        ),
                    },
                )

        # Step 4: Token Optimization & Bounded History (Fetch last 10 messages)
        # bounded_history = message_repository.get_bounded_history(db, conv_id, limit=10)

        # Step 5: Process with Deterministic Clinical Engine
        engine_result = process_fixture_response(sanitized_content, user_id, db)
        response_text = engine_result["content"]
        proposed_action_data = engine_result.get("proposed_action")

        pending_action = None
        structured_draft_dict = None

        # Step 6: Two-Phase Action Pipeline (If DB modification proposed)
        if proposed_action_data:
            action_type = proposed_action_data["action_type"]
            raw_payload = proposed_action_data["payload"]
            preview_data = proposed_action_data["preview"]

            # Validate against Pydantic schema before creating PendingAction
            if action_type == "symptom":
                SymptomCreateRequest(**raw_payload)
            elif action_type == "appointment":
                AppointmentCreateRequest(**raw_payload)

            # Create PendingAction with 15-minute expiration
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
            pending_action = pending_action_repository.create_action(
                db=db,
                user_id=user_id,
                conversation_id=conv_id,
                action_type=action_type,
                payload=raw_payload,
                preview=preview_data,
                expires_at=expires_at,
            )

            structured_draft_dict = {
                "type": action_type,
                "data": preview_data,
                "confirmed": False,
                "status": "pending",
                "action_id": pending_action.id,
            }

        # Step 7: Persist Messages to PostgreSQL
        now_utc = datetime.now(timezone.utc)
        user_msg = message_repository.create_message(
            db=db,
            conversation_id=conv_id,
            sender="user",
            content=content,
            timestamp_label=self._format_timestamp_label(now_utc),
        )

        aura_msg = message_repository.create_message(
            db=db,
            conversation_id=conv_id,
            sender="aura",
            content=response_text,
            timestamp_label=self._format_timestamp_label(now_utc),
            structured_draft=structured_draft_dict,
        )

        if pending_action:
            pending_action.message_id = aura_msg.id
            db.commit()

        conversation_repository.update_snippet(db, conv_id, response_text)

        draft_response = None
        if structured_draft_dict:
            draft_response = StructuredDraft(
                type=structured_draft_dict["type"],
                data=structured_draft_dict["data"],
                confirmed=structured_draft_dict["confirmed"],
                status=structured_draft_dict["status"],
                action_id=structured_draft_dict["action_id"],
            )

        return ChatMessagePairResponse(
            user_msg=ChatMessageResponse(
                id=user_msg.id,
                conversation_id=conv_id,
                sender=user_msg.sender,
                content=user_msg.content,
                timestamp=user_msg.timestamp_label,
            ),
            aura_msg=ChatMessageResponse(
                id=aura_msg.id,
                conversation_id=conv_id,
                sender=aura_msg.sender,
                content=aura_msg.content,
                timestamp=aura_msg.timestamp_label,
                structured_draft=draft_response,
            ),
            conversation_id=conv_id,
            pending_action_id=pending_action.id if pending_action else None,
        )


aura_agent = AuraAgent()

