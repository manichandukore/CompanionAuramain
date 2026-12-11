"""
Senior Sathi - Daily Health & Activity Summary Aggregator.
Collects every event from today (medicines, check-ins, pain logs/changes/resolutions,
medical reports, appointments, Aura AI chatbot conversations/actions, SOS alerts,
and other health activity updates) into a structured caregiver summary.
"""

from datetime import datetime, timedelta, timezone
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload

from app.models.appointment import Appointment
from app.models.audit import AuditLog
from app.models.aura import Conversation, Message, PendingAction
from app.models.check_in import CheckIn
from app.models.emergency import EmergencyContact, SOSEvent
from app.models.medication import Dose, Medication
from app.models.report import Report, ReportHistory
from app.models.symptom import Symptom, SymptomHistory
from app.repositories.emergency_repository import emergency_contact_repository
from app.repositories.user_repository import user_repository
from app.schemas.emergency import (
    DailySummaryContactInfo,
    DailySummaryHighlight,
    DailySummaryMetrics,
    DailySummaryPreviewResponse,
)
from app.services.medication_service import medication_service

IST = timezone(timedelta(hours=5, minutes=30))


def _to_ist(dt: Optional[datetime]) -> Optional[datetime]:
    """Convert a naive (assumed UTC) or aware datetime into IST."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST)


def _format_time_ist(dt: Optional[datetime]) -> str:
    ist_dt = _to_ist(dt)
    if not ist_dt:
        return ""
    return ist_dt.strftime("%I:%M %p").lstrip("0")


def _format_datetime_ist(dt: Optional[datetime]) -> str:
    ist_dt = _to_ist(dt)
    if not ist_dt:
        return ""
    return ist_dt.strftime("%d %b %Y, %I:%M %p")


def _truncate_text(text: Optional[str], max_len: int = 180) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def _friendly_mood(raw: Optional[str]) -> str:
    mapping = {
        "great": "Feeling Great",
        "good": "Feeling Good",
        "feeling_good": "Feeling Good",
        "okay": "Doing Okay",
        "low": "Not Feeling Well",
        "not_feeling_well": "Not Feeling Well",
        "distressed": "Needs Support",
        "need_help": "Needs Help",
    }
    if not raw:
        return "Recorded"
    return mapping.get(raw.lower(), raw.replace("_", " ").title())


def _friendly_action_type(raw: str) -> str:
    mapping = {
        "symptom": "Log Body Pain / Symptom",
        "medication": "Medication Schedule",
        "appointment": "Doctor Appointment",
        "check_in": "Daily Health Check-In",
        "reminder": "Reminder",
        "emergency_contact": "Emergency Contact",
        "dose": "Medication Dose",
    }
    return mapping.get(raw, raw.replace("_", " ").title())


class DailySummaryService:
    """Aggregates all daily wellness activity for an elder into structured highlights and plain text."""

    def _resolve_elder_info(
        self, db: Session, user_id: str
    ) -> Tuple[str, Optional[str], Optional[str]]:
        user = user_repository.get(db, user_id)
        profile = getattr(user, "profile", None)
        elder_name = (
            getattr(profile, "full_name", None)
            or getattr(user, "name", None)
            or "Senior Elder"
        )
        elder_phone = getattr(user, "phone", None)
        elder_city = getattr(profile, "city", None) or getattr(user, "city", None)
        return elder_name, elder_phone, elder_city

    def _eligible_contacts(
        self, db: Session, user_id: str
    ) -> Tuple[List[EmergencyContact], List[DailySummaryContactInfo]]:
        contacts = emergency_contact_repository.list_by_user(db, user_id)
        eligible = [
            DailySummaryContactInfo(
                id=c.id,
                name=c.name,
                relationship=c.relationship,
                email=c.email.strip(),
                phone=c.phone,
                is_primary=bool(c.is_primary),
            )
            for c in contacts
            if c.email and c.email.strip()
        ]
        return contacts, eligible

    def build_daily_summary(self, db: Session, user_id: str) -> DailySummaryPreviewResponse:
        """Build a complete deterministic summary of today's activity for the given elder."""
        now_ist = datetime.now(IST)
        today_date = now_ist.date()
        today_str = today_date.isoformat()
        date_label = now_ist.strftime("%A, %d %b %Y")
        now_hhmm = now_ist.strftime("%H:%M")

        def is_today_dt(dt: Optional[datetime]) -> bool:
            ist_dt = _to_ist(dt)
            return ist_dt is not None and ist_dt.date() == today_date

        elder_name, elder_phone, elder_city = self._resolve_elder_info(db, user_id)
        _, eligible_contacts = self._eligible_contacts(db, user_id)

        # Ensure today's scheduled doses exist before aggregating
        today_doses: List[Dose] = medication_service.generate_doses_for_date(
            db, user_id=user_id, target_date=today_str
        )

        # ------------------------------------------------------------------
        # 1. MEDICINES & DOSES TODAY
        # ------------------------------------------------------------------
        taken_items: List[str] = []
        upcoming_items: List[str] = []
        missed_items: List[str] = []

        for dose in today_doses:
            med = getattr(dose, "medication", None)
            med_name = med.name if med else "Medication"
            slot_label = f" ({dose.scheduled_slot.title()})" if dose.scheduled_slot else ""
            base_label = f"{med_name} {dose.dosage} scheduled {dose.scheduled_time}{slot_label}"

            if dose.status == "taken":
                taken_time = _format_time_ist(dose.taken_at) or "today"
                taken_items.append(f"TAKEN: {base_label} — taken at {taken_time}")
            elif dose.status in ("missed", "skipped"):
                missed_items.append(f"{dose.status.upper()}: {base_label}")
            else:
                if dose.scheduled_time < now_hhmm:
                    missed_items.append(f"OVERDUE / NOT YET TAKEN: {base_label}")
                else:
                    upcoming_items.append(f"UPCOMING: {base_label}")

        all_meds: List[Medication] = (
            db.query(Medication).filter(Medication.user_id == user_id).all()
        )
        meds_added_today: List[str] = []
        meds_updated_today: List[str] = []
        for med in all_meds:
            if is_today_dt(med.created_at):
                stock_info = f", stock: {med.current_stock}" if med.current_stock is not None else ""
                meds_added_today.append(
                    f"NEW MEDICINE ADDED: {med.name} ({med.dosage}, {med.frequency}{stock_info})"
                )
            elif is_today_dt(med.updated_at):
                meds_updated_today.append(
                    f"MEDICINE UPDATED: {med.name} ({med.dosage}, {med.frequency})"
                )

        med_items = taken_items + missed_items + upcoming_items + meds_added_today + meds_updated_today
        if not med_items:
            med_items = ["No medicines scheduled or updated for today."]

        if missed_items and taken_items:
            med_status = "attention"
        elif missed_items and not taken_items:
            med_status = "attention"
        elif taken_items or meds_added_today:
            med_status = "good"
        else:
            med_status = "info"

        med_summary_line = (
            f"{len(taken_items)} of {len(today_doses)} scheduled dose(s) taken today"
            if today_doses
            else "No doses scheduled today"
        )
        if missed_items:
            med_summary_line += f" • {len(missed_items)} missed/overdue"
        if upcoming_items:
            med_summary_line += f" • {len(upcoming_items)} upcoming"
        if meds_added_today:
            med_summary_line += f" • {len(meds_added_today)} new medicine(s) added"

        med_section = DailySummaryHighlight(
            category="medicines",
            title="Medicines & Doses Today",
            status=med_status,
            summary_line=med_summary_line,
            items=med_items,
        )

        # ------------------------------------------------------------------
        # 2. DAILY HEALTH CHECK-IN & VITALS
        # ------------------------------------------------------------------
        checkins_today: List[CheckIn] = [
            c
            for c in db.query(CheckIn)
            .filter(CheckIn.user_id == user_id)
            .order_by(CheckIn.created_at.desc())
            .all()
            if c.checkin_date == today_str or is_today_dt(c.created_at) or is_today_dt(c.updated_at)
        ]

        checkin_items: List[str] = []
        checkin_status = "info"
        for chk in checkins_today:
            mood_label = _friendly_mood(chk.mood)
            parts = [f"{chk.time_of_day.title()} Check-In ({_format_time_ist(chk.created_at) or today_str}): {mood_label}"]
            vitals = []
            if chk.systolic_bp and chk.diastolic_bp:
                vitals.append(f"BP {chk.systolic_bp}/{chk.diastolic_bp} mmHg")
            if chk.blood_sugar is not None:
                sugar_kind = f" ({chk.blood_sugar_type})" if chk.blood_sugar_type else ""
                vitals.append(f"Blood Sugar {chk.blood_sugar} mg/dL{sugar_kind}")
            if chk.sleep_hours is not None:
                vitals.append(f"Sleep {chk.sleep_hours}h")
            if chk.pain_score is not None:
                vitals.append(f"Pain {chk.pain_score}/10")
            if chk.water_glasses is not None:
                vitals.append(f"Water {chk.water_glasses} glasses")
            if vitals:
                parts.append("Vitals: " + ", ".join(vitals))
            if chk.symptom_notes:
                parts.append(f'Notes: "{_truncate_text(chk.symptom_notes, 140)}"')
            checkin_items.append(" — ".join(parts))

            raw_mood = (chk.mood or "").lower()
            bp_high = (chk.systolic_bp or 0) >= 140 or (chk.diastolic_bp or 0) >= 90
            if raw_mood in ("low", "not_feeling_well", "distressed", "need_help") or (chk.pain_score or 0) >= 6 or bp_high:
                checkin_status = "attention"
            elif checkin_status != "attention":
                checkin_status = "good"

        if not checkin_items:
            checkin_items = ["No daily health check-in recorded yet today."]
            checkin_summary_line = "No check-in submitted yet today."
        else:
            latest_mood = _friendly_mood(checkins_today[0].mood)
            checkin_summary_line = f"{len(checkins_today)} check-in(s) logged today • Latest: {latest_mood}"

        checkin_section = DailySummaryHighlight(
            category="check_in",
            title="Daily Check-In & Vitals",
            status=checkin_status,
            summary_line=checkin_summary_line,
            items=checkin_items,
        )

        # ------------------------------------------------------------------
        # 3. PAIN & SYMPTOMS (NEW, CHANGED, RESOLVED)
        # ------------------------------------------------------------------
        symptoms_all: List[Symptom] = (
            db.query(Symptom)
            .filter(Symptom.user_id == user_id)
            .order_by(Symptom.logged_at.desc())
            .all()
        )
        symptom_histories: List[SymptomHistory] = (
            db.query(SymptomHistory)
            .options(joinedload(SymptomHistory.symptom))
            .filter(SymptomHistory.user_id == user_id)
            .order_by(SymptomHistory.created_at.desc())
            .all()
        )

        new_pain_items: List[str] = []
        resolved_pain_items: List[str] = []
        changed_pain_items: List[str] = []

        new_pain_ids = set()
        resolved_pain_ids = set()

        for sym in symptoms_all:
            region = sym.region_name or sym.region_id
            side_txt = f", {sym.anatomical_side}" if sym.anatomical_side and sym.anatomical_side != "unspecified" else ""
            when_logged = _format_time_ist(sym.logged_at or sym.created_at)

            if is_today_dt(sym.logged_at) or is_today_dt(sym.created_at):
                new_pain_ids.add(sym.id)
                note_part = f' — "{_truncate_text(sym.notes, 110)}"' if sym.notes else ""
                new_pain_items.append(
                    f"NEW PAIN: {sym.symptom_name} at {region}{side_txt} "
                    f"(Pain {sym.pain_score}/10, status: {sym.status}, logged {when_logged}){note_part}"
                )

            if sym.status == "resolved" and is_today_dt(sym.resolved_at):
                resolved_pain_ids.add(sym.id)
                when_res = _format_time_ist(sym.resolved_at)
                resolved_pain_items.append(
                    f"RESOLVED TODAY: {sym.symptom_name} at {region}{side_txt} marked resolved at {when_res}"
                )

        seen_history_symptoms = set()
        for hist in symptom_histories:
            if not is_today_dt(hist.created_at):
                continue
            sym = hist.symptom
            sym_name = sym.symptom_name if sym else "Pain Entry"
            region = sym.region_name if sym else ""
            region_suffix = f" ({region})" if region else ""
            when_changed = _format_time_ist(hist.created_at)

            if hist.new_status == "resolved" and hist.symptom_id not in resolved_pain_ids:
                resolved_pain_ids.add(hist.symptom_id)
                note_part = f' — "{_truncate_text(hist.notes, 100)}"' if hist.notes else ""
                resolved_pain_items.append(
                    f"RESOLVED TODAY: {sym_name}{region_suffix} ({hist.previous_status or 'active'} -> resolved at {when_changed}){note_part}"
                )
            elif hist.previous_status is not None and hist.symptom_id not in seen_history_symptoms:
                seen_history_symptoms.add(hist.symptom_id)
                score_txt = f", pain {hist.pain_score}/10" if hist.pain_score is not None else ""
                note_part = f' — "{_truncate_text(hist.notes, 100)}"' if hist.notes else ""
                changed_pain_items.append(
                    f"PAIN UPDATED: {sym_name}{region_suffix}: {hist.previous_status} -> {hist.new_status}{score_txt} at {when_changed}{note_part}"
                )

        # Fallback: detect updated_at today without an explicit history record
        for sym in symptoms_all:
            if (
                sym.id not in new_pain_ids
                and sym.id not in resolved_pain_ids
                and sym.id not in seen_history_symptoms
                and is_today_dt(sym.updated_at)
                and sym.updated_at
                and sym.created_at
                and (sym.updated_at - sym.created_at).total_seconds() > 5
            ):
                seen_history_symptoms.add(sym.id)
                changed_pain_items.append(
                    f"PAIN UPDATED: {sym.symptom_name} ({sym.region_name}) — current pain {sym.pain_score}/10, status: {sym.status}"
                )

        active_pains = [s for s in symptoms_all if s.status != "resolved"]
        ongoing_items = [
            f"Ongoing Active Pain: {s.symptom_name} at {s.region_name} — {s.pain_score}/10 ({s.status})"
            for s in active_pains
            if s.id not in new_pain_ids and s.id not in seen_history_symptoms
        ][:4]

        pain_items = new_pain_items + resolved_pain_items + changed_pain_items + ongoing_items
        if not pain_items:
            pain_items = ["No new pain reports, pain updates, or unresolved active pains today."]

        has_severe_or_attention = any(
            (s.status == "attention" or s.pain_score >= 7) for s in active_pains
        )
        if has_severe_or_attention or new_pain_items or changed_pain_items:
            pain_status = "attention" if (has_severe_or_attention or new_pain_items) else "info"
        elif resolved_pain_items:
            pain_status = "good"
        else:
            pain_status = "good" if not active_pains else "info"

        pain_parts = []
        if new_pain_items:
            pain_parts.append(f"{len(new_pain_items)} new")
        if changed_pain_items:
            pain_parts.append(f"{len(changed_pain_items)} changed")
        if resolved_pain_items:
            pain_parts.append(f"{len(resolved_pain_items)} old pain resolved")
        if not pain_parts:
            pain_parts.append("No new pain changes today")
        pain_summary_line = " • ".join(pain_parts) + f" • {len(active_pains)} total active pain(s)"

        pain_section = DailySummaryHighlight(
            category="pain",
            title="Pain & Symptoms (New, Changed & Resolved)",
            status=pain_status,
            summary_line=pain_summary_line,
            items=pain_items,
        )

        # ------------------------------------------------------------------
        # 4. MEDICAL REPORTS ADDED OR UPDATED TODAY
        # ------------------------------------------------------------------
        reports_all: List[Report] = (
            db.query(Report)
            .options(joinedload(Report.observations), joinedload(Report.history))
            .filter(Report.user_id == user_id)
            .order_by(Report.uploaded_at.desc())
            .all()
        )

        reports_added_today_count = 0
        report_updates_today_count = 0
        report_items: List[str] = []
        report_status = "info"

        for rep in reports_all:
            added_today = (
                is_today_dt(rep.uploaded_at)
                or is_today_dt(rep.created_at)
                or rep.report_date == today_str
            )
            history_today = [h for h in (rep.history or []) if is_today_dt(getattr(h, "created_at", None))]
            updated_today = (
                not added_today
                and (
                    is_today_dt(rep.updated_at)
                    or bool(history_today)
                )
            )
            if not added_today and not updated_today:
                continue

            obs_list = rep.observations or []
            flagged = [
                o
                for o in obs_list
                if (o.status or "").lower() in ("high", "low", "critical", "attention", "borderline")
            ]
            obs_to_show = flagged[:4] if flagged else obs_list[:3]
            obs_text = ""
            if obs_to_show:
                obs_chunks = [
                    f"{o.metric_name}: {o.metric_value} {o.unit or ''}".strip() + f" [{o.status.upper()}]"
                    for o in obs_to_show
                ]
                obs_text = " | Findings: " + "; ".join(obs_chunks)

            meta = ", ".join(x for x in [rep.category, rep.lab_name, rep.doctor_name] if x)
            summary_snip = f' | Note: "{_truncate_text(rep.summary_note, 110)}"' if rep.summary_note else ""

            if added_today:
                reports_added_today_count += 1
                report_items.append(
                    f"NEW REPORT ADDED: {rep.title} ({meta}) at {_format_time_ist(rep.uploaded_at or rep.created_at)}{summary_snip}{obs_text}"
                )
            else:
                report_updates_today_count += 1
                report_items.append(
                    f"REPORT UPDATED TODAY: {rep.title} ({meta}) updated at {_format_time_ist(rep.updated_at)}{summary_snip}{obs_text}"
                )

            if flagged:
                report_status = "attention"
            elif report_status != "attention":
                report_status = "good"

        if not report_items:
            report_items = ["No new medical reports uploaded or edited today."]
            report_summary_line = "No new reports or lab updates today."
        else:
            report_summary_line = (
                f"{reports_added_today_count} new report(s) added • "
                f"{report_updates_today_count} existing report(s) updated today"
            )

        report_section = DailySummaryHighlight(
            category="reports",
            title="Medical Reports Today",
            status=report_status,
            summary_line=report_summary_line,
            items=report_items,
        )

        # ------------------------------------------------------------------
        # 5. DOCTOR APPOINTMENTS TODAY / ACTIVITY
        # ------------------------------------------------------------------
        appts_all: List[Appointment] = (
            db.query(Appointment)
            .filter(Appointment.user_id == user_id)
            .order_by(Appointment.date_time.asc())
            .all()
        )
        appt_items: List[str] = []
        appointments_today_count = 0
        next_upcoming: Optional[Appointment] = None

        for appt in appts_all:
            scheduled_today = is_today_dt(appt.date_time)
            touched_today = is_today_dt(appt.created_at) or is_today_dt(appt.updated_at)

            if scheduled_today or touched_today:
                appointments_today_count += 1
                tag = "APPOINTMENT TODAY" if scheduled_today else "APPOINTMENT BOOKED/UPDATED TODAY"
                when_str = _format_datetime_ist(appt.date_time)
                purpose_part = f" — Purpose: {appt.purpose}" if appt.purpose else ""
                rx_part = f" — Prescription: {_truncate_text(appt.prescriptions_provided, 100)}" if appt.prescriptions_provided else ""
                appt_items.append(
                    f"{tag}: {appt.doctor_name} ({appt.specialty}, {appt.clinic_hospital}) on {when_str} [{appt.status.upper()}]{purpose_part}{rx_part}"
                )

            appt_ist = _to_ist(appt.date_time)
            if (
                appt.status == "upcoming"
                and appt_ist is not None
                and appt_ist > now_ist
                and next_upcoming is None
            ):
                next_upcoming = appt

        if next_upcoming and not is_today_dt(next_upcoming.date_time):
            appt_items.append(
                f"Next Scheduled Visit: {next_upcoming.doctor_name} ({next_upcoming.specialty}) "
                f"at {next_upcoming.clinic_hospital} on {_format_datetime_ist(next_upcoming.date_time)}"
            )

        if not appt_items:
            appt_items = ["No appointments scheduled or modified today."]

        appt_section = DailySummaryHighlight(
            category="appointments",
            title="Doctor Appointments",
            status="info" if appointments_today_count == 0 else "good",
            summary_line=(
                f"{appointments_today_count} appointment event(s) today"
                if appointments_today_count
                else "No appointment today"
            ),
            items=appt_items,
        )

        # ------------------------------------------------------------------
        # 6. AURA CHATBOT CONVERSATIONS, ACTIONS & SOS EVENTS TODAY
        # ------------------------------------------------------------------
        conv_ids = [
            row[0]
            for row in db.query(Conversation.id)
            .filter(Conversation.user_id == user_id)
            .all()
        ]
        chat_messages_today: List[Message] = []
        if conv_ids:
            msgs = (
                db.query(Message)
                .filter(Message.conversation_id.in_(conv_ids))
                .order_by(Message.created_at.asc())
                .all()
            )
            chat_messages_today = [m for m in msgs if is_today_dt(m.created_at)]

        pending_actions_today: List[PendingAction] = [
            pa
            for pa in db.query(PendingAction)
            .filter(PendingAction.user_id == user_id)
            .order_by(PendingAction.created_at.asc())
            .all()
            if is_today_dt(pa.created_at)
            or is_today_dt(pa.confirmed_at)
            or is_today_dt(pa.updated_at)
        ]

        sos_today: List[SOSEvent] = [
            sos
            for sos in db.query(SOSEvent)
            .filter(SOSEvent.user_id == user_id)
            .order_by(SOSEvent.timestamp.desc())
            .all()
            if is_today_dt(sos.timestamp)
            or is_today_dt(sos.created_at)
            or is_today_dt(sos.resolved_at)
        ]

        chat_items: List[str] = []
        chat_status = "info"

        for sos in sos_today:
            chat_status = "attention"
            sos_time = _format_time_ist(sos.timestamp or sos.created_at)
            sos_note = f' — "{_truncate_text(sos.notes, 100)}"' if sos.notes else ""
            chat_items.append(
                f"SOS ALERT TODAY ({sos_time}): Triggered by {sos.triggered_by} [Status: {sos.status}]{sos_note}"
            )

        for pa in pending_actions_today:
            action_label = _friendly_action_type(pa.action_type)
            preview_title = ""
            if isinstance(pa.preview, dict):
                preview_title = pa.preview.get("title") or pa.preview.get("name") or ""
            detail = f" ({preview_title})" if preview_title else ""
            chat_items.append(
                f"AURA ACTION [{pa.status.upper()}]: {action_label}{detail} at {_format_time_ist(pa.confirmed_at or pa.created_at)}"
            )

        # Include up to 12 most recent user/aura messages from today so email stays concise
        recent_msgs = chat_messages_today[-12:]
        if len(chat_messages_today) > len(recent_msgs):
            chat_items.append(
                f"... showing latest {len(recent_msgs)} of {len(chat_messages_today)} chat messages today:"
            )
        for msg in recent_msgs:
            speaker = "Elder" if msg.sender == "user" else ("Aura AI" if msg.sender == "aura" else "System")
            t_str = msg.timestamp_label or _format_time_ist(msg.created_at)
            chat_items.append(f'{t_str} — {speaker}: "{_truncate_text(msg.content, 180)}"')

        if not chat_items:
            chat_items = ["No conversations with Aura AI or SOS triggers today."]
            chat_summary_line = "No Aura chatbot conversations today."
        else:
            if chat_status != "attention":
                chat_status = "good"
            chat_summary_line = (
                f"{len(chat_messages_today)} chat message(s) • "
                f"{len(pending_actions_today)} Aura-assisted action(s) • "
                f"{len(sos_today)} SOS event(s) today"
            )

        chat_section = DailySummaryHighlight(
            category="chatbot",
            title="Aura AI Chatbot & Safety Events Today",
            status=chat_status,
            summary_line=chat_summary_line,
            items=chat_items,
        )

        # ------------------------------------------------------------------
        # 7. OTHER ACTIVITY & AUDIT LOGS TODAY (Catch-all completeness)
        # ------------------------------------------------------------------
        ignored_actions = {"DAILY_SUMMARY_EMAILED", "LOGIN", "TOKEN_REFRESH"}
        audits_today: List[AuditLog] = [
            log
            for log in db.query(AuditLog)
            .filter(AuditLog.user_id == user_id)
            .order_by(AuditLog.created_at.desc())
            .all()
            if is_today_dt(log.created_at) and log.action not in ignored_actions
        ]

        other_items: List[str] = []
        for log in audits_today[:15]:
            action_label = log.action.replace("_", " ").title()
            entity_label = log.entity_type.replace("_", " ").title()
            t_str = _format_time_ist(log.created_at)
            other_items.append(f"{t_str} — {action_label} ({entity_label})")

        sections: List[DailySummaryHighlight] = [
            med_section,
            checkin_section,
            pain_section,
            report_section,
            appt_section,
            chat_section,
        ]
        if other_items:
            sections.append(
                DailySummaryHighlight(
                    category="activity",
                    title="Full Activity Audit Log Today",
                    status="info",
                    summary_line=f"{len(audits_today)} tracked platform event(s) today",
                    items=other_items,
                )
            )

        metrics = DailySummaryMetrics(
            doses_total=len(today_doses),
            doses_taken=len(taken_items),
            doses_upcoming=len(upcoming_items),
            doses_missed=len(missed_items),
            medications_added_today=len(meds_added_today),
            checkins_today=len(checkins_today),
            new_pains_today=len(new_pain_items),
            pain_changes_today=len(changed_pain_items),
            pains_resolved_today=len(resolved_pain_items),
            active_pains_total=len(active_pains),
            reports_added_today=reports_added_today_count,
            report_updates_today=report_updates_today_count,
            appointments_today=appointments_today_count,
            chat_messages_today=len(chat_messages_today),
            chatbot_actions_today=len(pending_actions_today),
            sos_events_today=len(sos_today),
        )

        headline = self._build_headline(elder_name, date_label, metrics)
        plain_text_summary = self._build_plain_text(elder_name, date_label, headline, sections)

        return DailySummaryPreviewResponse(
            summary_date=today_str,
            summary_date_label=date_label,
            generated_at=now_ist.isoformat(),
            elder_name=elder_name,
            elder_phone=elder_phone,
            elder_city=elder_city,
            headline=headline,
            plain_text_summary=plain_text_summary,
            metrics=metrics,
            sections=sections,
            eligible_email_contacts=eligible_contacts,
        )

    def _build_headline(
        self, elder_name: str, date_label: str, metrics: DailySummaryMetrics
    ) -> str:
        highlights: List[str] = []
        if metrics.doses_total > 0:
            highlights.append(f"{metrics.doses_taken}/{metrics.doses_total} medicines taken")
        if metrics.new_pains_today or metrics.pain_changes_today or metrics.pains_resolved_today:
            highlights.append(
                f"pain updates ({metrics.new_pains_today} new, "
                f"{metrics.pain_changes_today} changed, {metrics.pains_resolved_today} resolved)"
            )
        if metrics.reports_added_today or metrics.report_updates_today:
            highlights.append(
                f"{metrics.reports_added_today} new report(s)"
            )
        if metrics.chat_messages_today:
            highlights.append(f"{metrics.chat_messages_today} Aura chat message(s)")
        if not highlights:
            return f"Daily Health Summary for {elder_name} — {date_label}"
        return f"{elder_name} ({date_label}): " + ", ".join(highlights).capitalize() + "."

    def _build_plain_text(
        self,
        elder_name: str,
        date_label: str,
        headline: str,
        sections: List[DailySummaryHighlight],
    ) -> str:
        lines = [
            f"Senior Sathi — Daily Health Summary for {elder_name}",
            f"Date: {date_label}",
            headline,
            "",
        ]
        for sec in sections:
            lines.append(f"=== {sec.title} ({sec.summary_line}) ===")
            for item in sec.items:
                lines.append(f"  • {item}")
            lines.append("")
        return "\n".join(lines).strip()


daily_summary_service = DailySummaryService()

