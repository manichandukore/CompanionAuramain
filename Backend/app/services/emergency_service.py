import logging
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.orm import Session

from app.models.emergency import EmergencyContact, SOSEvent
from app.models.reminder import Notification
from app.repositories.audit_repository import audit_repository
from app.repositories.emergency_repository import (
    emergency_contact_repository,
    sos_event_repository,
)
from app.repositories.user_repository import user_repository
from app.schemas.emergency import (
    DailySummaryPreviewResponse,
    DailySummaryRecipientResult,
    DailySummarySendRequest,
    DailySummarySendResponse,
    EmergencyContactCreateRequest,
    EmergencyContactResponse,
    EmergencyContactUpdateRequest,
    EmergencyGuidance,
    SOSEventCreateRequest,
    SOSEventResponse,
)
from app.services.brevo_service import brevo_service
from app.services.daily_summary_service import daily_summary_service

logger = logging.getLogger("senior_sathi.emergency")


class EmergencyService:
    """
    Business service managing emergency contacts, manual SOS event records,
    and deterministic emergency guidance.

    Strict clinical & package guardrails:
    1. Senior Sathi ₹8,500 Advanced Standard Package is a local record-keeping and advisory wellness companion.
    2. Manual SOS creates an in-app local event record ONLY.
    3. Never claims an external phone call, SMS, or ambulance dispatch occurred.
    4. Deterministic guidance provides Indian national emergency hotlines (112, 102/108, 14567/1090)
       independent of the LLM.
    """

    def get_emergency_guidance(self) -> EmergencyGuidance:
        """Return deterministic, rule-based clinical emergency guidance."""
        return EmergencyGuidance()

    # ---------------------------------------------------------
    # Emergency Contacts Management
    # ---------------------------------------------------------

    def create_contact(
        self,
        db: Session,
        user_id: str,
        request: EmergencyContactCreateRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> EmergencyContactResponse:
        existing_count = emergency_contact_repository.count_by_user(db, user_id)
        # If explicitly marked primary or this is the senior's first contact, make it primary
        is_primary = request.is_primary or (existing_count == 0)

        if is_primary:
            emergency_contact_repository.unset_other_primaries(db, user_id=user_id)

        contact = EmergencyContact(
            user_id=user_id,
            name=request.name.strip(),
            relationship_name=request.relationship.strip(),
            phone=request.phone.strip(),
            email=request.email.strip() if request.email else None,
            alt_phone=request.alt_phone.strip() if request.alt_phone else None,
            is_primary=is_primary,
            address=request.address.strip() if request.address else None,
            can_receive_sos=request.can_receive_sos,
            whatsapp_enabled=request.whatsapp_enabled,
        )
        db.add(contact)
        db.commit()
        db.refresh(contact)

        # Sync with profile primary caregiver if designated primary
        if is_primary:
            self._sync_profile_caregiver(db, user_id, contact)

        audit_repository.log(
            db,
            action="EMERGENCY_CONTACT_CREATED",
            entity_type="emergency_contacts",
            entity_id=contact.id,
            user_id=user_id,
            details={"name": contact.name, "relationship": contact.relationship, "is_primary": contact.is_primary},
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return EmergencyContactResponse.model_validate(contact)

    def get_contact(
        self, db: Session, user_id: str, contact_id: str
    ) -> EmergencyContactResponse:
        contact = emergency_contact_repository.get_by_id_and_user(db, contact_id, user_id)
        if not contact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Emergency contact not found or access denied",
            )
        return EmergencyContactResponse.model_validate(contact)

    def list_contacts(self, db: Session, user_id: str) -> List[EmergencyContactResponse]:
        contacts = emergency_contact_repository.list_by_user(db, user_id)
        return [EmergencyContactResponse.model_validate(c) for c in contacts]

    def update_contact(
        self,
        db: Session,
        user_id: str,
        contact_id: str,
        request: EmergencyContactUpdateRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> EmergencyContactResponse:
        contact = emergency_contact_repository.get_by_id_and_user(db, contact_id, user_id)
        if not contact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Emergency contact not found or access denied",
            )

        update_data = request.model_dump(exclude_unset=True)

        if update_data.get("is_primary") is True:
            emergency_contact_repository.unset_other_primaries(
                db, user_id=user_id, exclude_contact_id=contact.id
            )

        if "relationship" in update_data:
            contact.relationship_name = update_data.pop("relationship")

        for key, value in update_data.items():
            if hasattr(contact, key) and value is not None:
                setattr(contact, key, value)

        db.add(contact)
        db.commit()
        db.refresh(contact)

        if contact.is_primary:
            self._sync_profile_caregiver(db, user_id, contact)

        audit_repository.log(
            db,
            action="EMERGENCY_CONTACT_UPDATED",
            entity_type="emergency_contacts",
            entity_id=contact.id,
            user_id=user_id,
            details={"id": contact.id, "is_primary": contact.is_primary},
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return EmergencyContactResponse.model_validate(contact)

    def delete_contact(
        self,
        db: Session,
        user_id: str,
        contact_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        contact = emergency_contact_repository.get_by_id_and_user(db, contact_id, user_id)
        if not contact:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Emergency contact not found or access denied",
            )

        db.delete(contact)
        db.commit()

        audit_repository.log(
            db,
            action="EMERGENCY_CONTACT_DELETED",
            entity_type="emergency_contacts",
            entity_id=contact_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    def _sync_profile_caregiver(self, db: Session, user_id: str, contact: EmergencyContact) -> None:
        try:
            user = user_repository.get(db, user_id)
            if user and user.profile:
                user.profile.primary_caregiver_name = contact.name
                user.profile.primary_caregiver_phone = contact.phone
                user.profile.primary_caregiver_relation = contact.relationship_name
                db.add(user.profile)
                db.commit()
        except Exception as e:
            logger.warning("Could not sync profile caregiver for user %s: %s", user_id, str(e))
            db.rollback()

    # ---------------------------------------------------------
    # Manual SOS Event Logging & Hotlines
    # ---------------------------------------------------------

    def trigger_sos(
        self,
        db: Session,
        user_id: str,
        request: SOSEventCreateRequest,
        background_tasks: Optional[BackgroundTasks] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> SOSEventResponse:
        """
        Record manual SOS trigger in local database and dispatch Brevo email alerts
        to all registered emergency contacts with email addresses.
        """
        disclaimer_note = (
            " [NOTICE: Senior Sathi dispatched Brevo email alerts to designated emergency contacts. "
            "Automated ambulance dispatch or telephone calls are not provided. Please dial 112 directly.]"
        )
        full_notes = (request.notes or "Manual SOS emergency event logged.") + disclaimer_note

        # Fetch elder user details for the email alert
        user = user_repository.get(db, user_id)
        profile = getattr(user, "profile", None)
        elder_name = (
            getattr(profile, "full_name", None)
            or getattr(user, "name", None)
            or "Senior Elder"
        )
        elder_phone = getattr(user, "phone", "") or "+91 00000 00000"
        elder_address = (
            getattr(profile, "city", None)
            or getattr(user, "city", None)
            or "New Delhi"
        )

        # Fetch user's registered emergency contacts
        contacts = emergency_contact_repository.list_by_user(db, user_id)
        email_recipients = [
            {"name": c.name, "email": c.email}
            for c in contacts
            if c.email and c.email.strip() and c.can_receive_sos
        ]

        # Build human-readable notified contacts list for audit log & record
        notified_list = []
        for c in contacts:
            c_desc = f"{c.name} ({c.phone})"
            if c.email:
                c_desc += f" [Email: {c.email}]"
            notified_list.append(c_desc)

        sos_event = SOSEvent(
            user_id=user_id,
            timestamp=datetime.now(timezone.utc),
            triggered_by=request.triggered_by or "Elder (Manual In-App Button)",
            status=request.status or "active",
            notified_contacts=notified_list,
            notes=full_notes,
        )
        db.add(sos_event)

        # Create urgent in-app notification for the user / app session
        notification = Notification(
            user_id=user_id,
            title="URGENT: Emergency SOS Event Broadcast",
            message=(
                f"Emergency SOS alert recorded. Email notifications dispatched via Brevo to {len(email_recipients)} contact(s). "
                "In any medical emergency, please dial 112 or 108 immediately."
            ),
            category="sos",
            priority="urgent",
            is_read=False,
            action_url="/sos",
        )
        db.add(notification)
        db.commit()
        db.refresh(sos_event)

        # Asynchronously dispatch Brevo email alerts to emergency contacts
        if email_recipients:
            if background_tasks:
                background_tasks.add_task(
                    brevo_service.send_sos_alerts_batch,
                    elder_name=elder_name,
                    elder_phone=elder_phone,
                    elder_address=elder_address,
                    contacts=email_recipients,
                    notes=request.notes,
                    timestamp=sos_event.timestamp,
                )
            else:
                brevo_service.send_sos_alerts_batch(
                    elder_name=elder_name,
                    elder_phone=elder_phone,
                    elder_address=elder_address,
                    contacts=email_recipients,
                    notes=request.notes,
                    timestamp=sos_event.timestamp,
                )

        audit_repository.log(
            db,
            action="SOS_EVENT_TRIGGERED",
            entity_type="sos_events",
            entity_id=sos_event.id,
            user_id=user_id,
            details={
                "status": sos_event.status,
                "email_alerts_queued": len(email_recipients),
                "email_recipients": [r["email"] for r in email_recipients],
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )

        guidance = self.get_emergency_guidance()
        res = SOSEventResponse.model_validate(sos_event)
        res.guidance = guidance
        return res

    def list_sos_events(
        self,
        db: Session,
        user_id: str,
        status_filter: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[SOSEventResponse]:
        events = sos_event_repository.list_by_user(
            db, user_id=user_id, status=status_filter, limit=limit, offset=offset
        )
        guidance = self.get_emergency_guidance()
        results = []
        for e in events:
            r = SOSEventResponse.model_validate(e)
            r.guidance = guidance
            results.append(r)
        return results

    def resolve_sos_event(
        self,
        db: Session,
        user_id: str,
        event_id: str,
        notes: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> SOSEventResponse:
        event = sos_event_repository.get_by_id_and_user(db, event_id, user_id)
        if not event:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SOS event record not found or access denied",
            )

        resolved_event = sos_event_repository.resolve_event(db, event, notes=notes)

        audit_repository.log(
            db,
            action="SOS_EVENT_RESOLVED",
            entity_type="sos_events",
            entity_id=resolved_event.id,
            user_id=user_id,
            details={"status": resolved_event.status, "resolved_at": resolved_event.resolved_at.isoformat() if resolved_event.resolved_at else None},
            ip_address=ip_address,
            user_agent=user_agent,
        )

        res = SOSEventResponse.model_validate(resolved_event)
        res.guidance = self.get_emergency_guidance()
        return res

    # ---------------------------------------------------------
    # Daily Health Summary Preview & Email Dispatch
    # ---------------------------------------------------------

    def get_daily_summary_preview(
        self, db: Session, user_id: str
    ) -> DailySummaryPreviewResponse:
        """Build today's complete health & activity summary without sending emails."""
        return daily_summary_service.build_daily_summary(db, user_id=user_id)

    def send_daily_summary_email(
        self,
        db: Session,
        user_id: str,
        data: Optional[DailySummarySendRequest] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> DailySummarySendResponse:
        """Aggregate today's full health summary and email it to selected/all emergency contacts with email."""
        preview = daily_summary_service.build_daily_summary(db, user_id=user_id)
        contacts = emergency_contact_repository.list_by_user(db, user_id)

        requested_ids = set(data.contact_ids) if (data and data.contact_ids) else None
        target_contacts = [
            c
            for c in contacts
            if c.email
            and c.email.strip()
            and (requested_ids is None or c.id in requested_ids)
        ]

        if not target_contacts:
            if requested_ids is not None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="None of the selected contacts have a valid email address.",
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No emergency contacts with an email address were found. Please add an email address to at least one contact first.",
            )

        contact_dicts = [
            {
                "id": c.id,
                "name": c.name,
                "relationship": c.relationship,
                "email": c.email.strip(),
            }
            for c in target_contacts
        ]

        custom_note = data.custom_note.strip() if (data and data.custom_note) else None
        raw_results = brevo_service.send_daily_summary_batch(
            summary_data=preview.model_dump(by_alias=False),
            contacts=contact_dicts,
            custom_note=custom_note,
        )

        recipients: List[DailySummaryRecipientResult] = []
        sent_count = 0
        simulated_count = 0
        failed_count = 0

        for idx, res in enumerate(raw_results):
            status_val = res.get("status", "error")
            fallback_contact = target_contacts[idx] if idx < len(target_contacts) else None
            if status_val == "sent":
                sent_count += 1
            elif status_val == "simulated":
                simulated_count += 1
            else:
                failed_count += 1

            recipients.append(
                DailySummaryRecipientResult(
                    contact_id=res.get("contactId") or (fallback_contact.id if fallback_contact else None),
                    name=res.get("name") or (fallback_contact.name if fallback_contact else "Caregiver"),
                    relationship=res.get("relationship") or (fallback_contact.relationship if fallback_contact else None),
                    email=res.get("recipient") or (fallback_contact.email or ""),
                    status=status_val,
                    message_id=res.get("messageId"),
                    error=res.get("error"),
                )
            )

        if sent_count > 0 and failed_count == 0:
            summary_msg = f"Today's health summary has been emailed to {sent_count} contact(s)."
        elif simulated_count > 0 and sent_count == 0 and failed_count == 0:
            summary_msg = (
                f"Email sending is running in simulation mode (Brevo disabled/unconfigured); "
                f"prepared summary for {simulated_count} contact(s)."
            )
        elif sent_count > 0 and failed_count > 0:
            summary_msg = (
                f"Emailed {sent_count} contact(s), but {failed_count} failed to deliver."
            )
        else:
            summary_msg = (
                f"Could not deliver summary email to {failed_count} contact(s). Please check email settings or try again."
            )

        audit_repository.log(
            db,
            action="DAILY_SUMMARY_EMAILED",
            entity_type="daily_summary",
            entity_id=preview.summary_date,
            user_id=user_id,
            details={
                "total_targeted": len(target_contacts),
                "sent_count": sent_count,
                "simulated_count": simulated_count,
                "failed_count": failed_count,
                "recipients": [r.email for r in recipients],
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return DailySummarySendResponse(
            summary_date=preview.summary_date,
            summary_date_label=preview.summary_date_label,
            elder_name=preview.elder_name,
            total_targeted=len(target_contacts),
            sent_count=sent_count,
            simulated_count=simulated_count,
            failed_count=failed_count,
            message=summary_msg,
            recipients=recipients,
            summary_preview=preview,
        )


emergency_service = EmergencyService()

