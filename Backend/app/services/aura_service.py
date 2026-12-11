from datetime import datetime, timezone
import json
import io
import shutil
import subprocess
import wave
import struct
import math
import logging
import uuid
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User
from app.repositories.chat_repository import (
    conversation_repository,
    message_repository,
)
from app.schemas.chat import ChatAttachment
from app.schemas.chat import (
    ChatMessagePairResponse,
    ChatConversationResponse,
    ChatConversationDetailResponse,
    ChatMessageResponse,
    ActionConfirmResponse,
    StructuredDraft,
    ConversationStartResponse,
    ConversationMessageResponse,
    ConversationEndResponse,
)
from app.agents.aura import (
    aura_agent,
    groq_client,
    confirmation_manager,
    LLMNotConfiguredError,
)
from app.agents.aura.prompts import is_telugu_request
from app.services.brevo_service import brevo_service
from app.services.aura.symptom_keywords import find_reported_health_symptoms

logger = logging.getLogger(__name__)


class AuraService:
    """
    Central Aura Service coordinating chat processing, voice STT/TTS,
    and action confirmations.
    """

    def process_chat(
        self,
        db: Session,
        user_id: str,
        content: str,
        conversation_id: Optional[str] = None,
        require_live_llm: bool = False,
        background_tasks: Optional[Any] = None,
        language: Optional[str] = None,
    ) -> ChatMessagePairResponse:
        pair = aura_agent.process_message(
            db=db,
            user_id=user_id,
            content=content,
            conversation_id=conversation_id,
            require_live_llm=require_live_llm,
            background_tasks=background_tasks,
            language=language,
        )
        return self._send_symptom_alert_if_eligible(
            db=db,
            user_id=user_id,
            content=content,
            language=language,
            pair=pair,
        )

    def _send_symptom_alert_if_eligible(
        self,
        db: Session,
        user_id: str,
        content: str,
        language: Optional[str],
        pair: ChatMessagePairResponse,
    ) -> ChatMessagePairResponse:
        draft = pair.aura_msg.structured_draft
        is_symptom_draft = bool(draft and draft.type == "symptom")
        reported_symptoms = find_reported_health_symptoms(content)
        if not is_symptom_draft and not reported_symptoms:
            return pair

        attachments = list(pair.aura_msg.attachments or [])
        if any(attachment.type == "sos" for attachment in attachments):
            return pair

        user = db.query(User).filter(User.id == user_id).first()
        profile = user.profile if user else None
        draft_data = (draft.data or {}) if is_symptom_draft else {}
        draft_symptom_name = str(
            draft_data.get("symptomName")
            or draft_data.get("symptom_name")
            or draft_data.get("name")
            or ""
        ).strip()
        detected_symptom_names = list(dict.fromkeys(symptom.label for symptom in reported_symptoms))
        if draft_symptom_name and detected_symptom_names:
            extra_symptoms = []
            for detected_name in detected_symptom_names:
                symptom_core = detected_name.split(" (", 1)[0].casefold()
                if symptom_core in draft_symptom_name.casefold():
                    continue
                if detected_name == "Pain / discomfort" and any(
                    term in draft_symptom_name.casefold()
                    for term in ("pain", "ache", "hurt", "headache")
                ):
                    continue
                extra_symptoms.append(detected_name)
            symptom_name = ", ".join([draft_symptom_name, *extra_symptoms])
        else:
            symptom_name = draft_symptom_name or ", ".join(detected_symptom_names) or "Reported health symptom"
        symptom_name = symptom_name[:160]

        raw_body_region = (
            draft_data.get("bodyRegionName")
            or draft_data.get("regionName")
            or draft_data.get("bodyRegionCode")
            or draft_data.get("body_region_id")
        )
        body_region = str(raw_body_region).strip()[:80] if raw_body_region else None
        if body_region and body_region.casefold() in {"general", "general / whole body", "unspecified area"}:
            body_region = None
        onset_duration = str(
            draft_data.get("onsetDuration")
            or draft_data.get("onset_duration")
            or ""
        ).strip()[:120]
        pain_related = is_symptom_draft and any(
            word in f"{symptom_name} {content}".casefold()
            for word in ("pain", "ache", "headache", "hurt", "ნొప్పి", "తలనొప్పి")
        )
        pain_score = None
        if pain_related:
            try:
                pain_score = max(0, min(10, int(float(
                    draft_data.get("severity", draft_data.get("painScore", 5))
                ))))
            except (TypeError, ValueError):
                pain_score = 5

        contact = None
        status_value = "not_sent"
        reason = ""
        if not profile or not profile.caregiver_sync:
            reason = "caregiver_sync_disabled"
        else:
            son_contacts = sorted(
                (
                    candidate
                    for candidate in (user.emergency_contacts if user else [])
                    if "son" in str(candidate.relationship_name or "").casefold()
                    and candidate.email
                    and candidate.email.strip()
                ),
                key=lambda candidate: not candidate.is_primary,
            )
            contact = son_contacts[0] if son_contacts else None
            if not contact:
                reason = "son_email_missing"
            else:
                result = brevo_service.send_symptom_alert(
                    elder_name=profile.full_name or user.email,
                    contact_name=contact.name,
                    contact_email=contact.email,
                    symptom_name=symptom_name,
                    body_region=body_region,
                    pain_score=pain_score,
                    onset_duration=onset_duration or None,
                )
                status_value = str(result.get("status") or "failed")
                if status_value == "simulated":
                    reason = "email_service_unconfigured"
                elif status_value != "sent":
                    reason = "email_dispatch_failed"

        alert = {
            "status": status_value,
            "reason": reason,
            "symptomName": symptom_name,
            "emailedContacts": (
                [{"name": contact.name, "status": status_value}]
                if contact
                else []
            ),
        }
        attachments.append(
            ChatAttachment(
                type="caregiver_alert",
                id=f"caregiver_{uuid.uuid4().hex[:12]}",
                name=json.dumps(alert, ensure_ascii=False),
            )
        )

        use_telugu = is_telugu_request(content, language)
        if is_symptom_draft and use_telugu:
            reply = f"మీకు {symptom_name} ఇబ్బంది కలిగిస్తున్నందుకు బాధగా ఉంది, గారు. బాడీ మ్యాప్ కోసం ఒక డ్రాఫ్ట్ సిద్ధం చేశాను; సేవ్ చేయడానికి దయచేసి దాన్ని సరిచూసి “Confirm & Save” నొక్కండి."
        elif is_symptom_draft:
            reply = f"I'm sorry you're dealing with {symptom_name.lower()}, ji. I've prepared a Body Map draft; please review it and tap “Confirm & Save” before it becomes part of your record."
        elif draft and use_telugu:
            reply = pair.aura_msg.content
        elif draft:
            reply = pair.aura_msg.content
        elif use_telugu:
            reply = f"మీకు {symptom_name} ఇబ్బంది కలిగిస్తున్నందుకు బాధగా ఉంది, గారు."
        else:
            reply = f"I'm sorry you're experiencing {symptom_name.lower()}, ji."

        if use_telugu:
            if status_value == "sent" and contact:
                reply += f" మీ కుమారుడు {contact.name} గారికి మీ ఆరోగ్యం గురించి ఇమెయిల్ పంపాను."
            elif reason == "caregiver_sync_disabled":
                reply += " Caregiver Sync ఆఫ్‌లో ఉంది, కాబట్టి మీ ఆరోగ్య వివరాలను ఎవరికీ ఇమెయిల్ చేయలేదు."
            elif reason == "son_email_missing":
                reply += " మీ కుమారుడి ఇమెయిల్ చిరునామా సేవ్ కాలేదు, కాబట్టి నేను ఇమెయిల్ పంపలేదు. Emergency Contacts‌లో ఆయన ఇమెయిల్ జోడించండి."
            elif reason == "email_service_unconfigured":
                reply += " ఇమెయిల్ సేవ సిద్ధంగా లేదు, కాబట్టి సందేశం పంపలేదు."
            else:
                reply += " ఇమెయిల్ పంపడం పూర్తి కాలేదు; మీ కుమారుడికి సందేశం చేరిందని నేను నిర్ధారించలేకపోయాను."
        else:
            if status_value == "sent" and contact:
                reply += f" I emailed {contact.name} a brief health update."
            elif reason == "caregiver_sync_disabled":
                reply += " Caregiver Sync is off, so I have not emailed anyone or shared your health details."
            elif reason == "son_email_missing":
                reply += " I haven't emailed your son because no eligible son contact with an email is saved. Add his email under Emergency Contacts to enable alerts."
            elif reason == "email_service_unconfigured":
                reply += " The email service is not configured, so I haven't sent an email."
            else:
                reply += " I couldn't confirm email delivery, so please contact your son directly if you need him to know right away."

        pair.aura_msg.content = reply
        pair.aura_msg.attachments = attachments
        message_repository.update_response_content_and_attachments(
            db=db,
            message_id=pair.aura_msg.id,
            content=reply,
            attachments=[
                attachment.model_dump(by_alias=True)
                for attachment in attachments
            ],
        )
        return pair

    def transcribe_voice(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Transcribes audio using Groq Whisper model or Sarvam Saaras STT with automatic detection.
        """
        from app.services.sarvam_service import sarvam_service

        # If Sarvam STT is configured and selected
        if getattr(settings, "STT_PROVIDER", "").lower() == "sarvam" and sarvam_service.is_configured:
            try:
                return sarvam_service.transcribe_audio(
                    audio_bytes=audio_bytes,
                    filename=filename,
                    language_code=language or "unknown",
                )
            except Exception as e:
                logger.warning(f"Sarvam STT failed: {e}. Falling back to Groq Whisper.")

        if not groq_client.is_stt_configured:
            # Fallback to Sarvam if Groq key absent
            if sarvam_service.is_configured:
                return sarvam_service.transcribe_audio(audio_bytes=audio_bytes, filename=filename, language_code=language)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Voice transcription is not configured. Please supply LLM_API_KEY or SARVAM_API_KEY.",
            )

        raw_lang = str(language or "").strip().lower()
        norm_lang: Optional[str] = None
        if raw_lang and raw_lang != "auto":
            norm_lang = "te" if raw_lang.startswith("te") else "en"
        try:
            return groq_client.transcribe_audio(audio_bytes=audio_bytes, filename=filename, language=norm_lang)
        except Exception as e:
            logger.error(f"Voice transcription failed: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Speech transcription failed: {str(e)}",
            )

    def generate_speech_with_engine(
        self,
        text: str,
        language: str = "te-IN",
    ) -> tuple[bytes, str]:
        """
        Generates TTS speech audio using Sarvam Bulbul v3 (Neha voice) for Telugu & English,
        falling back to Piper or chime audio generator on transient error or unconfigured key.
        """
        from app.services.sarvam_service import sarvam_service
        from app.agents.aura.prompts import is_telugu_request

        # 1. Primary: Sarvam AI Bulbul v3 with Neha Voice
        if sarvam_service.is_configured and (
            getattr(settings, "TTS_PROVIDER", "sarvam").lower() == "sarvam" or not shutil.which("piper")
        ):
            try:
                target_lang = "te-IN" if (str(language).lower().startswith("te") or is_telugu_request(text)) else "en-IN"
                return sarvam_service.synthesize_speech(text=text, target_lang=target_lang)
            except Exception as e:
                logger.warning(f"Sarvam TTS synthesis failed: {e}. Falling back to Piper / secondary generator.")

        # 2. Secondary: Local Piper TTS
        piper_bin = shutil.which("piper")
        if piper_bin:
            try:
                cmd = [piper_bin, "--model", "en_US-lessac-medium", "--output_raw"]
                proc = subprocess.run(
                    cmd,
                    input=text.encode("utf-8"),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=10,
                )
                if proc.returncode == 0 and proc.stdout:
                    wav_io = io.BytesIO()
                    with wave.open(wav_io, "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(22050)
                        wf.writeframes(proc.stdout)
                    return wav_io.getvalue(), "piper"
            except Exception as e:
                logger.warning(f"Piper binary execution failed: {e}. Falling back to audio tone generator.")

        # 3. Tertiary: Audio chime generator
        sample_rate = 16000
        duration = 0.5
        freq = 440.0
        n_samples = int(sample_rate * duration)

        wav_io = io.BytesIO()
        with wave.open(wav_io, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            frames = bytearray()
            for i in range(n_samples):
                t = float(i) / sample_rate
                val = int(math.sin(2.0 * math.pi * freq * t) * 16384.0 * math.exp(-3.0 * t))
                frames.extend(struct.pack("<h", val))
            wf.writeframes(frames)

        return wav_io.getvalue(), "fallback_chime"

    def generate_speech(
        self,
        text: str,
        language: str = "en_US",
    ) -> bytes:
        """
        Generates TTS speech audio using Piper or fallback audio generator.
        """
        audio_bytes, _ = self.generate_speech_with_engine(text=text, language=language)
        return audio_bytes

    def list_conversations(self, db: Session, user_id: str) -> List[ChatConversationResponse]:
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

    def get_conversation(self, db: Session, user_id: str, conversation_id: str) -> ChatConversationDetailResponse:
        conv = conversation_repository.get_by_id_and_user(db, conversation_id, user_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied.",
            )
        messages = message_repository.list_by_conversation(db, conversation_id)
        return ChatConversationDetailResponse(
            id=conv.id,
            title=conv.title,
            last_message_snippet=conv.last_message_snippet,
            updated_at=conv.updated_at,
            created_at=conv.created_at,
            messages=[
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
            ],
        )

    def get_messages(self, db: Session, user_id: str, conversation_id: str) -> List[ChatMessageResponse]:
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

    def delete_conversation(self, db: Session, user_id: str, conversation_id: str) -> bool:
        success = conversation_repository.deactivate(db, conversation_id, user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied.",
            )
        return True

    def confirm_action(
        self,
        db: Session,
        user_id: str,
        action_id: str,
        updates: Optional[Dict[str, Any]] = None,
    ) -> ActionConfirmResponse:
        return confirmation_manager.confirm_action(
            db=db,
            action_id=action_id,
            user_id=user_id,
            updates=updates,
        )

    def cancel_action(self, db: Session, user_id: str, action_id: str) -> Dict[str, Any]:
        return confirmation_manager.cancel_action(db=db, action_id=action_id, user_id=user_id)

    def start_conversation(
        self,
        db: Session,
        user_id: str,
        language: Optional[str] = None,
        title: Optional[str] = None,
        mode: Optional[str] = "continuous",
    ) -> ConversationStartResponse:
        from app.repositories.user_repository import user_repository
        from app.agents.aura.prompts import is_telugu_request

        user = user_repository.get(db, user_id)
        elder_full_name = getattr(user, "name", None) or "Elder"
        profile = getattr(user, "profile", None) if user else None
        if profile and getattr(profile, "full_name", None):
            elder_full_name = profile.full_name
        elder_name = elder_full_name.split()[0] if elder_full_name else "Elder"

        conv = conversation_repository.create_conversation(
            db=db,
            user_id=user_id,
            title=title or "Continuous Bilingual Consultation",
        )

        use_telugu = is_telugu_request(text=None, language=language)
        if use_telugu:
            welcome_text = (
                f"చెప్పండి {elder_name} గారు, నేను వింటున్నాను. మీ ఆరోగ్యం గురించి ఏమి తెలుసుకోవాలనుకుంటున్నారు?"
            )
        else:
            welcome_text = (
                f"I'm here, {elder_name} ji. What would you like to talk about?"
            )

        now_utc = datetime.now(timezone.utc)
        timestamp_label = now_utc.strftime("Today, %I:%M %p")
        msg = message_repository.create_message(
            db=db,
            conversation_id=conv.id,
            sender="aura",
            content=welcome_text,
            timestamp_label=timestamp_label,
        )

        init_resp = ChatMessageResponse(
            id=msg.id,
            conversation_id=conv.id,
            sender="aura",
            content=msg.content,
            timestamp=msg.timestamp_label,
            structured_draft=None,
            attachments=None,
        )
        return ConversationStartResponse(
            session_id=conv.id,
            title=conv.title,
            initial_message=init_resp,
            detected_language="te" if use_telugu else "en",
            conversation_state="LISTENING",
        )

    def process_conversation_message(
        self,
        db: Session,
        user_id: str,
        session_id: Optional[str],
        content: str,
        language: Optional[str] = None,
        is_interruption: bool = False,
        background_tasks: Optional[Any] = None,
        require_live_llm: bool = False,
    ) -> ConversationMessageResponse:
        from app.agents.aura.prompts import detect_language

        if session_id:
            existing_conv = conversation_repository.get(db, session_id)
            if existing_conv and existing_conv.user_id != user_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation session not found.",
                )

        pair = self.process_chat(
            db=db,
            user_id=user_id,
            content=content,
            conversation_id=session_id,
            require_live_llm=require_live_llm,
            background_tasks=background_tasks,
            language=language,
        )

        detected_lang = detect_language(text=content, language=language)

        is_explicit_end = False
        aura_attachments = getattr(pair.aura_msg, "attachments", None) or []
        for att in aura_attachments:
            att_type = getattr(att, "type", None) or (att.get("type") if isinstance(att, dict) else None)
            if att_type == "conversation_end":
                is_explicit_end = True
                break

        conv = conversation_repository.get(db, pair.conversation_id)
        if conv and not conv.is_active:
            is_explicit_end = True

        conv_state = "ENDED" if is_explicit_end else "RESPONDING"

        action_result = None
        if pair.aura_msg.structured_draft:
            action_result = {
                "type": pair.aura_msg.structured_draft.type,
                "data": pair.aura_msg.structured_draft.data,
                "status": pair.aura_msg.structured_draft.status,
            }

        return ConversationMessageResponse(
            session_id=pair.conversation_id,
            user_message=pair.user_msg,
            aura_message=pair.aura_msg,
            detected_language=detected_lang,
            conversation_state=conv_state,
            is_explicit_end=is_explicit_end,
            structured_draft=pair.aura_msg.structured_draft,
            pending_action_id=pair.pending_action_id,
            action_result=action_result,
        )

    def end_conversation(
        self,
        db: Session,
        user_id: str,
        session_id: Optional[str] = None,
        reason: Optional[str] = None,
        language: Optional[str] = None,
    ) -> ConversationEndResponse:
        from app.repositories.user_repository import user_repository
        from app.agents.aura.prompts import is_telugu_request

        target_id = session_id
        if target_id:
            conversation_repository.deactivate(db, target_id, user_id)
        else:
            active_convs = conversation_repository.list_by_user(db, user_id)
            if active_convs:
                target_id = active_convs[0].id
                conversation_repository.deactivate(db, target_id, user_id)
            else:
                target_id = "session_ended"

        use_telugu = is_telugu_request(text=reason, language=language)
        user = user_repository.get(db, user_id)
        profile = getattr(user, "profile", None) if user else None
        elder_full_name = (getattr(profile, "full_name", None) or "Elder").strip()
        elder_name = elder_full_name.split()[0] if elder_full_name else "Elder"

        if use_telugu:
            farewell = f"ఖచ్చితంగా {elder_name} గారు! మీతో మాట్లాడినందుకు చాలా సంతోషం. మీ ఆరోగ్యాన్ని జాగ్రత్తగా చూసుకోండి. నమస్తే!"
        else:
            farewell = f"Certainly, {elder_name} ji! It was a pleasure assisting you today. Take good care of your health, and remember I am always here whenever you need me. Goodbye!"

        return ConversationEndResponse(
            session_id=target_id,
            success=True,
            conversation_state="ENDED",
            farewell_message=farewell,
        )


aura_service = AuraService()
