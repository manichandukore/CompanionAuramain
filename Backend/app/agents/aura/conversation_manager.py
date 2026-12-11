"""
Aura Conversation Manager.
Maintains bounded memory, conversation context, and user isolation.
"""
import json
import re
from datetime import date
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.aura import Conversation, Message
from app.repositories.chat_repository import conversation_repository, message_repository
from app.repositories.user_repository import user_repository
from app.repositories.medication_repository import medication_repository
from app.repositories.symptom_repository import symptom_repository
from app.agents.aura.prompts import AURA_SYSTEM_PROMPT, has_telugu_script, is_telugu_request


class ConversationManager:
    """
    Manages bounded conversation history and session isolation.
    """

    @staticmethod
    def get_or_create_conversation(
        db: Session,
        user_id: str,
        conversation_id: Optional[str] = None,
        default_title: str = "Aura Wellness Chat",
    ) -> Conversation:
        return conversation_repository.get_or_create(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
            default_title=default_title,
        )

    @staticmethod
    def _build_clinical_context(
        db: Session,
        user_id: Optional[str],
        elder_name: str,
        current_user_message: str,
        language: Optional[str] = None,
        recent_messages: Optional[List[Message]] = None,
    ) -> str:
        today_iso = date.today().isoformat()
        use_telugu = is_telugu_request(text=current_user_message, language=language)
        # If the user sent a numeric/punctuation short reply (e.g. "650", "8", "9:00")
        # preserve Telugu if the active conversation was just in Telugu.
        if (
            not use_telugu
            and recent_messages
            and not re.search(r"[A-Za-z]{2,}", current_user_message or "")
        ):
            for prev in reversed(recent_messages[-2:]):
                if has_telugu_script(getattr(prev, "content", None)):
                    use_telugu = True
                    break

        lang_label = (
            "Telugu (te - respond in Telugu script తెలుగు while using English values for tool calls)"
            if use_telugu
            else "English (en)"
        )

        lines = [
            "CURRENT USER CONTEXT:",
            f"Patient Name: {elder_name}",
            f"Today's Date: {today_iso}",
            f"Detected Language: {lang_label}",
        ]

        if not user_id:
            return "\n".join(lines)

        try:
            user = user_repository.get(db, user_id)
            profile = getattr(user, "profile", None) if user else None
            if profile:
                lines.append(f"Age: {profile.age} | Gender: {profile.gender} | City: {profile.city}")
                if profile.blood_group:
                    lines.append(f"Blood Group: {profile.blood_group}")
                if profile.primary_doctor_name:
                    doc_info = profile.primary_doctor_name
                    if profile.primary_doctor_clinic:
                        doc_info += f" ({profile.primary_doctor_clinic})"
                    lines.append(f"Primary Doctor: {doc_info}")
                if profile.primary_caregiver_name:
                    cg_info = profile.primary_caregiver_name
                    if profile.primary_caregiver_relation:
                        cg_info += f" ({profile.primary_caregiver_relation})"
                    lines.append(f"Primary Caregiver: {cg_info}")

            from app.services.medication_service import medication_service

            meds = medication_repository.list_by_user(db, user_id, is_active=True)[:8]
            if meds:
                med_summaries = [
                    f"{m.name} {m.dosage} ({m.frequency}, {m.instructions})" for m in meds
                ]
                lines.append("Active Medications: " + "; ".join(med_summaries))

            sched_intel = medication_service.get_schedule_intelligence(db, user_id)
            lines.append(
                f"Local Time ({sched_intel['timezone']}): {sched_intel['today']} {sched_intel['currentTimeFormatted']}"
            )
            lines.append(f"Medication Schedule Summary: {sched_intel['spokenSummary']}")
            if sched_intel["todayDoses"]:
                dose_briefs = [
                    f"{d['medicationName']} {d['dosage']} at {d['scheduledTimeFormatted']} [{d['status']}]"
                    for d in sched_intel["todayDoses"][:10]
                ]
                lines.append("Today's Doses: " + "; ".join(dose_briefs))

            symptoms = [
                s for s in symptom_repository.list_by_user(db, user_id)
                if getattr(s, "status", "monitoring") != "resolved"
            ][:6]
            if symptoms:
                sym_summaries = [
                    f"{s.symptom_name} [{s.region_id}, severity {s.pain_score}/10]" for s in symptoms
                ]
                lines.append("Active Body Map Symptoms: " + "; ".join(sym_summaries))
        except Exception:
            pass

        return "\n".join(lines)

    @staticmethod
    def build_llm_messages(
        db: Session,
        conversation_id: str,
        current_user_message: str,
        elder_name: str = "Elder",
        limit: int = 20,
        user_id: Optional[str] = None,
        language: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Builds bounded message array for LLM context.
        """
        # Fetch most recent N messages in chronological order
        recent_msgs = message_repository.get_bounded_history(db, conversation_id, limit=limit)

        clinical_context = ConversationManager._build_clinical_context(
            db=db,
            user_id=user_id,
            elder_name=elder_name,
            current_user_message=current_user_message,
            language=language,
            recent_messages=recent_msgs,
        )
        messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": f"{AURA_SYSTEM_PROMPT}\n\n{clinical_context}",
            }
        ]

        for m in recent_msgs:
            role = "user" if m.sender == "user" else "assistant"
            msg_text = m.content or ""
            if role == "assistant" and m.structured_draft and isinstance(m.structured_draft, dict):
                draft_type = m.structured_draft.get("type", "action")
                draft_status = m.structured_draft.get("status", "pending")
                draft_data = m.structured_draft.get("data") or {}
                compact_summary = json.dumps(
                    {k: v for k, v in draft_data.items() if k != "actionId"},
                    default=str,
                )
                msg_text = (
                    f"{msg_text}\n[Structured Draft ({draft_type}, status={draft_status}): "
                    f"{compact_summary[:350]}]"
                )
            messages.append({"role": role, "content": msg_text})

        messages.append({"role": "user", "content": current_user_message})
        return messages


conversation_manager = ConversationManager()

