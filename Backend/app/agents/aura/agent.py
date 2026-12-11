import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories.chat_repository import (
    conversation_repository,
    message_repository,
    pending_action_repository,
)
from app.repositories.user_repository import user_repository
from app.schemas.chat import (
    ChatMessageResponse,
    ChatMessagePairResponse,
    StructuredDraft,
)
from app.agents.aura.llm_client import groq_client, LLMNotConfiguredError, GroqRateLimitError, GroqAPIError
from app.agents.aura.safety_guard import safety_guard
from app.agents.aura.tool_registry import AURA_TOOLS, READ_TOOLS, WRITE_TOOLS, NAV_TOOLS, EMERGENCY_TOOLS
from app.agents.aura.action_executor import action_executor
from app.agents.aura.confirmation_manager import confirmation_manager
from app.agents.aura.conversation_manager import conversation_manager
from app.agents.aura.intent_classifier import intent_classifier
from app.agents.aura.prompts import is_telugu_request
from app.services.aura.fixtures import process_fixture_response
from app.services.aura.screening import trigger_emergency_response

logger = logging.getLogger(__name__)


class AuraAgent:
    """
    Centralized Aura AI Clinical Agent.
    Connects Groq LLM tool calling with Senior Sathi domain services and safety guardrails.
    """

    def _persist_emergency_pair(
        self,
        db: Session,
        conv_id: str,
        user_content: str,
        emergency_result: Dict[str, Any],
    ) -> ChatMessagePairResponse:
        sos_attachment = {
            "type": "sos",
            "id": emergency_result.get("sos_event_id") or "sos_alert",
            "name": json.dumps(
                {
                    "action": "emergency_sos",
                    "sosEventId": emergency_result.get("sos_event_id"),
                    "emailedContacts": emergency_result.get("emailed_contacts") or [],
                    "matchedPhrase": emergency_result.get("matched_phrase"),
                }
            ),
        }
        return self._build_and_persist_pair(
            db=db,
            conv_id=conv_id,
            user_content=user_content,
            aura_content=emergency_result["content"],
            structured_draft=None,
            pending_action_id=None,
            extra_attachments=[sos_attachment],
        )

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
        background_tasks: Optional[Any] = None,
        language: Optional[str] = None,
    ) -> ChatMessagePairResponse:
        # 1. Resolve or create conversation
        conversation = conversation_manager.get_or_create_conversation(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
            default_title="Aura Wellness Chat",
        )
        conv_id = conversation.id

        # Fetch elder name from profile for personalization
        user = user_repository.get(db, user_id)
        profile = getattr(user, "profile", None) if user else None
        elder_full_name = (getattr(profile, "full_name", None) or getattr(user, "name", None) or "Elder").strip()
        elder_name = elder_full_name.split()[0] if elder_full_name else "Elder"

        # 2. Step 1: Emergency Warning Screening (deterministic, bypasses LLM)
        emergency_result = safety_guard.screen_emergency(
            content,
            user_id,
            db,
            background_tasks=background_tasks,
            language=language,
        )
        if emergency_result:
            return self._persist_emergency_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                emergency_result=emergency_result,
            )

        # 3. Step 2: Prompt Injection and Jailbreak Screening
        is_injection, refusal_text = safety_guard.check_prompt_injection(content)
        if is_injection:
            return self._build_and_persist_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                aura_content=refusal_text,
                structured_draft=None,
                pending_action_id=None,
            )

        # 4. Step 3: Check LLM Configuration
        if require_live_llm and not groq_client.is_configured:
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

        # 5. Step 4: Live Groq LLM Execution if configured
        if groq_client.is_configured:
            try:
                return self._process_with_groq(
                    db=db,
                    user_id=user_id,
                    conv_id=conv_id,
                    content=content,
                    elder_name=elder_full_name,
                    language=language,
                    background_tasks=background_tasks,
                )
            except (GroqRateLimitError, GroqAPIError, Exception) as e:
                logger.error(f"Groq API call error: {str(e)}")
                if require_live_llm:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Groq LLM communication error: {str(e)}",
                    )
                # Fall back to deterministic handling on transient error in development/test
                return self._process_deterministic_fallback(
                    db=db,
                    user_id=user_id,
                    conv_id=conv_id,
                    content=content,
                    elder_name=elder_name,
                    language=language,
                )

        # 6. Step 5: Deterministic Fallback Pipeline (Used when LLM keys not provided)
        return self._process_deterministic_fallback(
            db=db,
            user_id=user_id,
            conv_id=conv_id,
            content=content,
            elder_name=elder_name,
            language=language,
        )

    def _process_with_groq(
        self,
        db: Session,
        user_id: str,
        conv_id: str,
        content: str,
        elder_name: str,
        language: Optional[str] = None,
        background_tasks: Optional[Any] = None,
    ) -> ChatMessagePairResponse:
        messages = conversation_manager.build_llm_messages(
            db=db,
            conversation_id=conv_id,
            current_user_message=content,
            elder_name=elder_name,
            user_id=user_id,
            language=language,
        )

        response = groq_client.chat_completion(
            messages=messages,
            tools=AURA_TOOLS,
            tool_choice="auto",
        )

        tool_calls = response.get("tool_calls")
        if not tool_calls:
            return self._build_and_persist_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                aura_content=response.get("content", ""),
            )

        tool_call = tool_calls[0]
        func = tool_call.get("function", {})
        tool_name = func.get("name")
        try:
            tool_args = json.loads(func.get("arguments", "{}"))
        except Exception:
            tool_args = {}

        # 0. IMMEDIATE EMERGENCY TOOL EXECUTION (Dispatches SOS emails immediately without draft delay)
        if tool_name in EMERGENCY_TOOLS:
            reason = str(tool_args.get("reason") or content[:80] or "medical emergency").strip()
            emergency_result = trigger_emergency_response(
                text=content,
                category="emergency_sos",
                matched_phrase=reason,
                user_id=user_id,
                db=db,
                background_tasks=background_tasks,
                language=language,
            )
            return self._persist_emergency_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                emergency_result=emergency_result,
            )

        # A. READ OPERATION
        if tool_name in READ_TOOLS:
            read_result = action_executor.execute_read_tool(tool_name, tool_args, user_id, db)
            
            follow_up_messages = list(messages)
            follow_up_messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": [tool_call],
            })
            follow_up_messages.append({
                "role": "tool",
                "tool_call_id": tool_call.get("id", "call_1"),
                "name": tool_name,
                "content": json.dumps(read_result),
            })

            second_resp = groq_client.chat_completion(messages=follow_up_messages, tools=None)
            final_text = second_resp.get("content", f"Here is the requested information for {tool_name}.")
            return self._build_and_persist_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                aura_content=final_text,
            )

        # B. NAVIGATION & SESSION OPERATION
        elif tool_name in NAV_TOOLS:
            nav_data = action_executor.execute_navigation_tool(tool_name, tool_args)
            use_telugu = is_telugu_request(content, language)
            if nav_data.get("action") == "end_conversation":
                farewell = response.get("content") or (
                    f"ఖచ్చితంగా {elder_name} గారు! మీతో మాట్లాడినందుకు చాలా సంతోషం. మీ ఆరోగ్యాన్ని జాగ్రత్తగా చూసుకోండి. నమస్తే!"
                    if use_telugu
                    else f"Certainly, {elder_name} ji! It was a pleasure assisting you. Take good care of your health, and remember I am always here whenever you need me. Goodbye!"
                )
                end_attachment = {"type": "conversation_end", "id": "end_conv", "name": "end_conversation"}
                return self._build_and_persist_pair(
                    db=db,
                    conv_id=conv_id,
                    user_content=content,
                    aura_content=farewell,
                    extra_attachments=[end_attachment],
                )

            screen_name = nav_data.get("screen", "the requested page")
            default_nav_msg = (
                f"{elder_name} గారు, {screen_name} పేజీని మీ కోసం తెరుస్తున్నాను."
                if use_telugu
                else f"Navigating to {screen_name} for you, {elder_name} ji."
            )
            aura_text = response.get("content") or default_nav_msg
            return self._build_and_persist_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                aura_content=aura_text,
                navigation_data=nav_data,
            )

        # C. WRITE OPERATION (Two-Phase Confirmation)
        elif tool_name in WRITE_TOOLS:
            pending_action, draft_dict, val_err = confirmation_manager.prepare_pending_action(
                db=db,
                user_id=user_id,
                conversation_id=conv_id,
                tool_name=tool_name,
                arguments=tool_args,
            )

            use_telugu = is_telugu_request(content, language)
            if val_err:
                err_msg = (
                    f"ఈ అప్‌డేట్ పూర్తి చేయడానికి, {val_err}"
                    if use_telugu
                    else f"To complete this update, {val_err}"
                )
                return self._build_and_persist_pair(
                    db=db,
                    conv_id=conv_id,
                    user_content=content,
                    aura_content=err_msg,
                )

            preview_type = draft_dict.get("type", "update") if draft_dict else "update"
            type_labels_te = {
                "symptom": "లక్షణం (బాడీ మ్యాప్)",
                "medication": "మందుల వివరాలు",
                "appointment": "డాక్టర్ అపాయింట్‌మెంట్",
                "dose": "మందు మోతాదు నమోదు",
                "check_in": "రోజువారీ చెక్-ఇన్",
                "emergency_contact": "అత్యవసర కాంటాక్ట్",
            }
            if use_telugu:
                type_te = type_labels_te.get(preview_type, preview_type)
                confirmation_message = (
                    f"{elder_name} గారు, మీ {type_te} కోసం డ్రాఫ్ట్ కార్డ్ సిద్ధం చేశాను. "
                    "దయచేసి క్రింది కార్డ్‌లోని వివరాలను సరిచూసి (అవసరమైతే Edit నొక్కి మార్చి), సేవ్ చేయడానికి 'Confirm & Save' నొక్కండి."
                )
            else:
                confirmation_message = (
                    f"I have prepared this {preview_type} draft for you, {elder_name} ji. "
                    "Please review the pre-filled details in the card below (you can edit any field before saving) and click 'Confirm & Save' to record it in your health portal."
                )

            return self._build_and_persist_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                aura_content=confirmation_message,
                structured_draft=draft_dict,
                pending_action_id=pending_action.id if pending_action else None,
            )

        return self._build_and_persist_pair(
            db=db,
            conv_id=conv_id,
            user_content=content,
            aura_content=response.get("content", "I am here to assist your wellness."),
        )

    def _process_deterministic_fallback(
        self,
        db: Session,
        user_id: str,
        conv_id: str,
        content: str,
        elder_name: str,
        language: Optional[str] = None,
    ) -> ChatMessagePairResponse:
        use_telugu = is_telugu_request(content, language)
        # Check navigation intents first
        intent, conf, entities = intent_classifier.classify(content)
        if intent == "navigate_screen":
            screen = entities.get("screen", "/dashboard")
            nav_data = {"action": "navigate_screen", "screen": screen, "reason": "User command"}
            nav_msg = (
                f"{elder_name} గారు, {screen} పేజీని మీ కోసం తెరుస్తున్నాను."
                if use_telugu
                else f"Navigating to {screen} for you, {elder_name} ji."
            )
            return self._build_and_persist_pair(
                db=db,
                conv_id=conv_id,
                user_content=content,
                aura_content=nav_msg,
                navigation_data=nav_data,
            )

        # Preserve multi-turn context if this turn is a follow-up answer or adjustment
        effective_content = content
        recent_history = message_repository.get_bounded_history(db, conv_id, limit=6)
        active_user_turns = []
        recent_user_turns = []
        for msg in reversed(recent_history):
            if msg.sender == "user" and msg.content:
                recent_user_turns.append(msg.content)
            draft_status = msg.structured_draft.get("status") if isinstance(msg.structured_draft, dict) else None
            if msg.sender == "aura" and msg.structured_draft and draft_status in ("confirmed", "discarded"):
                break
            if msg.sender == "user" and msg.content:
                active_user_turns.append(msg.content)
        active_user_turns.reverse()
        recent_user_turns.reverse()

        is_standalone_command = (
            intent.startswith("get_")
            or intent
            in {
                "explain_medical_report",
                "analytics_query",
                "emergency_sos",
                "greeting",
                "acknowledgement",
                "record_medication_dose",
                "end_conversation",
            }
        )
        lower_content = content.casefold().strip()
        follow_up_prefixes = (
            "and ",
            "also ",
            "what about ",
            "how about ",
            "what time ",
            "how many ",
            "how much ",
            "for ",
            "after ",
            "before ",
            "at ",
            "around ",
            "it is ",
            "it's ",
            "that is ",
            "that's ",
        )
        is_short_answer = lower_content in {
            "yes",
            "no",
            "yeah",
            "yep",
            "nope",
            "okay",
            "ok",
            "sure",
            "అవును",
            "కాదు",
            "సరే",
        }
        is_numeric_answer = bool(
            re.fullmatch(
                r"(?:\d+(?:/\d+)?(?:\s*(?:out of 10|mg|ml|days?))?|"
                r"(?:at|around)\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)",
                lower_content,
            )
        )
        is_contextual_follow_up = (
            is_short_answer
            or is_numeric_answer
            or lower_content.startswith(follow_up_prefixes)
        )
        prior_context = active_user_turns or recent_user_turns
        if prior_context and not is_standalone_command and is_contextual_follow_up:
            effective_content = f"{' . '.join(prior_context[-2:])} . {content}"

        # Process through clinical fixture engine
        previous_response = next(
            (
                msg.content
                for msg in reversed(recent_history)
                if msg.sender == "aura" and msg.content
            ),
            None,
        )
        fixture_res = process_fixture_response(
            effective_content,
            user_id,
            db,
            previous_response=previous_response,
        )
        response_text = fixture_res.get("content", "I am here to assist your wellness.")
        proposed_action_data = fixture_res.get("proposed_action")

        pending_action = None
        structured_draft_dict = None

        if proposed_action_data:
            action_type = proposed_action_data["action_type"]
            raw_payload = proposed_action_data["payload"]
            preview_data = proposed_action_data["preview"]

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

            preview_data["actionId"] = pending_action.id
            structured_draft_dict = {
                "type": action_type,
                "data": preview_data,
                "confirmed": False,
                "status": "pending",
                "action_id": pending_action.id,
            }
            if use_telugu:
                type_labels_te = {
                    "symptom": "లక్షణం (బాడీ మ్యాప్)",
                    "medication": "మందుల వివరాలు",
                    "appointment": "డాక్టర్ అపాయింట్‌మెంట్",
                    "dose": "మందు మోతాదు నమోదు",
                    "check_in": "రోజువారీ చెక్-ఇన్",
                    "emergency_contact": "అత్యవసర కాంటాక్ట్",
                }
                type_te = type_labels_te.get(action_type, action_type)
                response_text = (
                    f"{elder_name} గారు, మీ {type_te} కోసం డ్రాఫ్ట్ కార్డ్ సిద్ధం చేశాను. "
                    "దయచేసి క్రింది కార్డ్‌లోని వివరాలను సరిచూసి (అవసరమైతే Edit నొక్కి మార్చి), సేవ్ చేయడానికి 'Confirm & Save' నొక్కండి."
                )

        return self._build_and_persist_pair(
            db=db,
            conv_id=conv_id,
            user_content=content,
            aura_content=response_text,
            structured_draft=structured_draft_dict,
            pending_action_id=pending_action.id if pending_action else None,
            extra_attachments=fixture_res.get("attachments"),
        )

    def _build_and_persist_pair(
        self,
        db: Session,
        conv_id: str,
        user_content: str,
        aura_content: str,
        structured_draft: Optional[Dict[str, Any]] = None,
        pending_action_id: Optional[str] = None,
        navigation_data: Optional[Dict[str, Any]] = None,
        extra_attachments: Optional[list] = None,
    ) -> ChatMessagePairResponse:
        now_utc = datetime.now(timezone.utc)
        timestamp_label = self._format_timestamp_label(now_utc)

        user_msg = message_repository.create_message(
            db=db,
            conversation_id=conv_id,
            sender="user",
            content=user_content,
            timestamp_label=timestamp_label,
        )

        aura_attachments = list(extra_attachments) if extra_attachments else []
        if navigation_data:
            aura_attachments.append({"type": "navigation", "id": "nav_1", "name": json.dumps(navigation_data)})
        if not aura_attachments:
            aura_attachments = None

        aura_msg = message_repository.create_message(
            db=db,
            conversation_id=conv_id,
            sender="aura",
            content=aura_content,
            timestamp_label=timestamp_label,
            structured_draft=structured_draft,
            attachments=aura_attachments,
        )

        if pending_action_id:
            action = pending_action_repository.get(db, pending_action_id)
            if action:
                action.message_id = aura_msg.id
                db.commit()

        conversation_repository.update_snippet(db, conv_id, aura_content)

        draft_response = None
        if structured_draft:
            draft_response = StructuredDraft(
                type=structured_draft.get("type", "update"),
                data=structured_draft.get("data", {}),
                confirmed=structured_draft.get("confirmed", False),
                status=structured_draft.get("status", "pending"),
                action_id=structured_draft.get("action_id"),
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
                attachments=aura_attachments,
            ),
            conversation_id=conv_id,
            pending_action_id=pending_action_id,
        )


aura_agent = AuraAgent()
