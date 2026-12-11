"""
Aura Confirmation Manager.
Manages the two-phase confirmation pipeline for all WRITE operations.
Enforces zero direct LLM writes and explicit user review.
"""
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.aura import PendingAction
from app.repositories.chat_repository import message_repository, pending_action_repository
from app.repositories.medication_repository import dose_repository
from app.repositories.user_repository import user_repository
from app.schemas.chat import ActionConfirmResponse
from app.schemas.medication import MedicationCreateRequest, DoseUpdateRequest
from app.schemas.symptom import SymptomCreateRequest
from app.schemas.appointment import AppointmentCreateRequest
from app.schemas.check_in import CheckInCreateRequest
from app.schemas.emergency import EmergencyContactCreateRequest, SOSEventCreateRequest

from app.services.medication_service import medication_service
from app.services.symptom_service import symptom_service
from app.services.appointment_service import appointment_service
from app.services.check_in_service import check_in_service
from app.services.emergency_service import emergency_service


def _normalize_scheduled_times(raw_times: Any) -> List[str]:
    """Normalize times (e.g. '9:00 PM', '21:00', ['09:00']) into sorted 24-hour HH:MM strings."""
    if not raw_times:
        return ["09:00"]
    items = [t.strip() for t in raw_times.split(",")] if isinstance(raw_times, str) else list(raw_times)
    normalized: List[str] = []
    for item in items:
        s = str(item or "").strip()
        if not s:
            continue
        m_12h = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)$", s, re.IGNORECASE)
        if m_12h:
            hr = int(m_12h.group(1))
            mn = int(m_12h.group(2) or "0")
            mer = m_12h.group(3).lower()
            if mer == "pm" and hr < 12:
                hr += 12
            elif mer == "am" and hr == 12:
                hr = 0
            if 0 <= hr <= 23 and 0 <= mn <= 59:
                normalized.append(f"{hr:02d}:{mn:02d}")
            continue
        m_24h = re.match(r"^(\d{1,2}):(\d{2})$", s)
        if m_24h:
            hr, mn = int(m_24h.group(1)), int(m_24h.group(2))
            if 0 <= hr <= 23 and 0 <= mn <= 59:
                normalized.append(f"{hr:02d}:{mn:02d}")
    return sorted(list(set(normalized))) or ["09:00"]


def _normalize_instructions(raw_val: Any) -> str:
    s = str(raw_val or "").strip().lower().replace("-", "_").replace(" ", "_")
    if "empty" in s:
        return "empty_stomach"
    if "before" in s:
        return "before_meal"
    if "after" in s:
        return "after_meal"
    if "with" in s:
        return "with_meal"
    return "after_meal"


def _normalize_pain_type(raw_val: Any) -> str:
    pain_type = str(raw_val or "dull-ache").strip().lower()
    if pain_type in ("throbbing", "sharp", "dull-ache", "burning", "stiffness", "tingling"):
        return pain_type
    if "throb" in pain_type:
        return "throbbing"
    if "sharp" in pain_type:
        return "sharp"
    if "burn" in pain_type:
        return "burning"
    if "stiff" in pain_type:
        return "stiffness"
    if "tingl" in pain_type or "numb" in pain_type:
        return "tingling"
    return "dull-ache"


def _normalize_region_code(raw_region: Any, symptom_hint: str = "") -> str:
    region_id = str(raw_region or "").strip().lower().replace("_", "-")
    aliases = {
        "knee-right": "knee-r",
        "right-knee": "knee-r",
        "knee-left": "knee-l",
        "left-knee": "knee-l",
        "shoulder-right": "shoulder-r",
        "right-shoulder": "shoulder-r",
        "shoulder-left": "shoulder-l",
        "left-shoulder": "shoulder-l",
        "lower-back": "lumbar",
        "back": "lumbar",
        "headache": "head",
        "cranio": "head",
        "stomach": "abdomen",
        "belly": "abdomen",
    }
    if region_id in aliases:
        return aliases[region_id]
    if region_id:
        return region_id
    hint = (symptom_hint or "").lower()
    if any(k in hint for k in ("head", "migraine", "తలనొప్పి", "తల")):
        return "head"
    if "right" in hint and "knee" in hint:
        return "knee-r"
    if "left" in hint and "knee" in hint:
        return "knee-l"
    if "knee" in hint or "మోకాలి" in hint:
        return "knee-r"
    if "neck" in hint or "మెడ" in hint:
        return "neck"
    if "stomach" in hint or "abdom" in hint or "కడుపు" in hint:
        return "abdomen"
    if "shoulder" in hint or "భుజ" in hint:
        return "shoulder-r"
    return "lumbar"


def _get_profile_defaults(db: Session, user_id: str) -> Dict[str, str]:
    user = user_repository.get(db, user_id)
    profile = getattr(user, "profile", None) if user else None
    return {
        "doctor_name": (getattr(profile, "primary_doctor_name", None) or "Dr. Example"),
        "clinic_hospital": (getattr(profile, "primary_doctor_clinic", None) or "Apollo Clinic"),
    }


def _normalize_frequency(raw_val: Any) -> str:
    s = str(raw_val or "").strip().lower().replace("-", "_").replace(" ", "_")
    if s in {"once_daily", "twice_daily", "thrice_daily", "as_needed", "custom"}:
        return s
    if any(tok in s for tok in ("twice", "two", "2_time", "2x")):
        return "twice_daily"
    if any(tok in s for tok in ("thrice", "three", "3_time", "3x")):
        return "thrice_daily"
    if any(tok in s for tok in ("as_needed", "sos", "needed")):
        return "as_needed"
    return "once_daily"


def _normalize_iso_date(raw_val: Any, default_today: bool = False) -> Optional[str]:
    s = str(raw_val or "").strip()
    if not s:
        return date.today().isoformat() if default_today else None
    low = s.lower()
    if low == "today":
        return date.today().isoformat()
    if low == "tomorrow":
        return (date.today() + timedelta(days=1)).isoformat()
    try:
        return date.fromisoformat(s[:10]).isoformat()
    except ValueError:
        return date.today().isoformat() if default_today else None


def _safe_int(raw_val: Any, default: int) -> int:
    if raw_val is None or raw_val == "":
        return default
    try:
        return max(0, int(raw_val))
    except (TypeError, ValueError):
        m = re.search(r"\d+", str(raw_val))
        return max(0, int(m.group(0))) if m else default


class ConfirmationManager:
    """
    Two-Phase Confirmation Manager:
    Phase 1: Validates and creates an ephemeral PendingAction (15 min TTL) with preview.
    Phase 2: Confirms, revalidates, executes via domain services, and records audit.
    """

    @staticmethod
    def prepare_pending_action(
        db: Session,
        user_id: str,
        conversation_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> Tuple[Optional[PendingAction], Optional[Dict[str, Any]], Optional[str]]:
        """
        Validates arguments against schemas and creates a PendingAction.
        Returns (pending_action, draft_dict, validation_error).
        """
        now_utc = datetime.now(timezone.utc)
        expires_at = now_utc + timedelta(minutes=15)

        action_type = "medication"
        preview_data: Dict[str, Any] = {}
        payload_data = dict(arguments)

        try:
            defaults = _get_profile_defaults(db, user_id)

            if tool_name == "add_medication":
                action_type = "medication"
                med_name = str(arguments.get("name") or "").strip()
                if not med_name or med_name.lower() in {
                    "medicine",
                    "medication",
                    "tablet",
                    "pill",
                    "new tablet",
                    "a tablet",
                    "new medicine",
                }:
                    return None, None, "please let me know the specific medicine name you would like to add."

                raw_dosage = str(arguments.get("dosage") or "").strip()
                if raw_dosage.isdigit():
                    raw_dosage = f"{raw_dosage}mg"
                elif not raw_dosage:
                    raw_dosage = "650mg" if "dolo" in med_name.lower() else "500mg"

                freq = _normalize_frequency(arguments.get("frequency"))
                sched_times = _normalize_scheduled_times(arguments.get("scheduled_times"))
                instr = _normalize_instructions(arguments.get("instructions"))
                purpose = str(arguments.get("purpose") or "").strip() or (
                    "Fever and pain relief" if "dolo" in med_name.lower() else "Health maintenance"
                )
                prescribed_by = str(arguments.get("prescribed_by") or "").strip() or defaults["doctor_name"]
                start_dt = _normalize_iso_date(arguments.get("start_date"), default_today=True)
                end_dt = _normalize_iso_date(arguments.get("end_date"), default_today=False)
                if not end_dt and "only" in str(arguments.get("frequency") or "").lower() and "today" in str(arguments.get("frequency") or "").lower():
                    end_dt = start_dt
                stock_val = _safe_int(arguments.get("current_stock"), 30)
                refill_val = _safe_int(arguments.get("refill_threshold"), 7)

                # Validate against schema
                req = MedicationCreateRequest(
                    name=med_name,
                    dosage=raw_dosage,
                    frequency=freq,
                    scheduled_times=sched_times,
                    instructions=instr,
                    purpose=purpose,
                    prescribed_by=prescribed_by,
                    start_date=start_dt,
                    end_date=end_dt,
                    current_stock=stock_val,
                    refill_threshold=refill_val,
                )
                payload_data = req.model_dump()
                preview_data = {
                    "medicineName": req.name,
                    "name": req.name,
                    "dosage": req.dosage,
                    "frequency": req.frequency,
                    "scheduledTimes": req.scheduled_times,
                    "instructions": req.instructions,
                    "purpose": req.purpose,
                    "currentStock": req.current_stock,
                    "startDate": req.start_date,
                    "endDate": req.end_date,
                    "prescribedBy": req.prescribed_by,
                    "actionSubtype": "add_medication",
                }

            elif tool_name == "record_medication_dose":
                action_type = "dose"
                dose_id = arguments.get("dose_id")
                dose_status = arguments.get("status", "taken")
                med_name_hint = str(arguments.get("medication_name") or "").strip()
                time_hint = str(arguments.get("scheduled_time") or "").strip().lower()

                resolved_dose = None
                if dose_id:
                    resolved_dose = dose_repository.get_by_id_and_user(db, dose_id, user_id)

                if not resolved_dose:
                    today_local = medication_service.get_user_now(db, user_id).date().isoformat()
                    today_doses = medication_service.generate_doses_for_date(db, user_id, today_local)
                    candidates = [d for d in today_doses if d.status in ("pending", "snoozed")]
                    if med_name_hint:
                        name_matches = [
                            d for d in candidates
                            if d.medication and med_name_hint.lower() in d.medication.name.lower()
                        ]
                        if name_matches:
                            candidates = name_matches
                    if time_hint:
                        slot_matches = [
                            d for d in candidates
                            if time_hint in (d.scheduled_slot or "").lower() or time_hint in (d.scheduled_time or "").lower()
                        ]
                        if slot_matches:
                            candidates = slot_matches
                    if candidates:
                        resolved_dose = candidates[0]

                if not resolved_dose:
                    return None, None, "no scheduled pending dose was found for today. Which medicine did you take?"

                med_name = resolved_dose.medication.name if resolved_dose.medication else (med_name_hint or "Prescribed Medicine")
                payload_data = {
                    "dose_id": resolved_dose.id,
                    "status": dose_status,
                    "medication_name": med_name,
                    "scheduled_time": resolved_dose.scheduled_time,
                }
                preview_data = {
                    "doseId": resolved_dose.id,
                    "medicationName": med_name,
                    "dosage": resolved_dose.dosage,
                    "scheduledTime": resolved_dose.scheduled_time,
                    "newStatus": dose_status,
                    "actionSubtype": "record_dose",
                }

            elif tool_name == "record_symptom":
                action_type = "symptom"
                symptom_name = str(arguments.get("symptom_name") or "").strip()
                raw_region = arguments.get("body_region_id") or arguments.get("region_id") or ""
                region_id = _normalize_region_code(raw_region, symptom_hint=symptom_name)
                if not symptom_name:
                    symptom_name = f"{region_id.replace('-', ' ').title()} Discomfort"

                pain_type = _normalize_pain_type(arguments.get("pain_type"))
                raw_sev = arguments.get("severity") if arguments.get("severity") is not None else arguments.get("pain_score")
                if raw_sev is not None:
                    severity = max(0, min(10, int(raw_sev)))
                else:
                    lower_sym = symptom_name.lower()
                    severity = 3 if "mild" in lower_sym else (8 if "severe" in lower_sym else 5)
                onset = str(arguments.get("onset_duration") or "").strip() or "Today"
                notes = arguments.get("notes")

                req = SymptomCreateRequest(
                    region_id=region_id,
                    symptom_name=symptom_name,
                    pain_score=severity,
                    pain_type=pain_type,
                    onset_duration=onset,
                    notes=notes,
                    source="aura_chat",
                    verified_by_patient=True,
                )
                payload_data = req.model_dump()
                preview_data = {
                    "regionId": req.region_id,
                    "bodyRegionCode": req.region_id,
                    "regionName": req.symptom_name,
                    "symptomName": req.symptom_name,
                    "severity": req.pain_score,
                    "painScore": req.pain_score,
                    "painType": req.pain_type,
                    "onsetDuration": req.onset_duration,
                    "duration": req.onset_duration,
                    "notes": req.notes,
                    "actionSubtype": "record_symptom",
                }

            elif tool_name == "create_appointment":
                action_type = "appointment"
                req = AppointmentCreateRequest(
                    doctor_name=arguments.get("doctor_name") or defaults["doctor_name"],
                    specialty=arguments.get("specialty", "General Medicine"),
                    clinic_hospital=arguments.get("clinic_hospital") or defaults["clinic_hospital"],
                    date_time=arguments.get("date_time", now_utc.isoformat()),
                    type=arguments.get("type", "in_person"),
                    purpose=arguments.get("purpose", "Consultation"),
                )
                payload_data = req.model_dump()
                preview_data = {
                    "doctorName": req.doctor_name,
                    "specialty": req.specialty,
                    "dateTime": req.date_time.isoformat() if hasattr(req.date_time, "isoformat") else str(req.date_time),
                    "clinicHospital": req.clinic_hospital,
                    "purpose": req.purpose,
                    "actionSubtype": "create_appointment",
                }

            elif tool_name == "cancel_appointment":
                action_type = "appointment"
                appt_id = arguments.get("appointment_id")
                doctor_name = arguments.get("doctor_name", "Doctor Visit")
                payload_data = {"appointment_id": appt_id, "action": "cancel"}
                preview_data = {
                    "appointmentId": appt_id,
                    "doctorName": doctor_name,
                    "actionSubtype": "cancel_appointment",
                }

            elif tool_name == "submit_daily_checkin":
                action_type = "check_in"
                req = CheckInCreateRequest(
                    mood=arguments.get("mood", "good"),
                    sleep_hours=float(arguments.get("sleep_hours", 7.0)),
                    energy_level=arguments.get("energy_level", "moderate"),
                    sleep_quality=arguments.get("sleep_quality", "restful"),
                    pain_level=arguments.get("pain_level", 0),
                    notes=arguments.get("notes"),
                )
                payload_data = req.model_dump()
                preview_data = {
                    "mood": req.mood,
                    "sleepHours": req.sleep_hours,
                    "energyLevel": req.energy_level,
                    "painLevel": req.pain_level,
                    "actionSubtype": "submit_checkin",
                }

            elif tool_name == "add_emergency_contact":
                action_type = "emergency_contact"
                req = EmergencyContactCreateRequest(
                    name=arguments.get("name", ""),
                    relationship=arguments.get("relationship", "Family"),
                    phone=arguments.get("phone", ""),
                    email=arguments.get("email"),
                    is_primary=bool(arguments.get("is_primary", False)),
                )
                payload_data = req.model_dump()
                preview_data = {
                    "name": req.name,
                    "relationship": req.relationship,
                    "phone": req.phone,
                    "email": req.email,
                    "isPrimary": req.is_primary,
                    "actionSubtype": "add_emergency_contact",
                }

            elif tool_name == "initiate_emergency_sos":
                action_type = "reminder"
                reason = arguments.get("reason", "Manual emergency SOS requested by user")
                payload_data = {"reason": reason}
                preview_data = {
                    "reason": reason,
                    "actionSubtype": "emergency_sos",
                }

            else:
                return None, None, f"Unsupported write tool: {tool_name}"

        except Exception as e:
            return None, None, f"Validation failed: {str(e)}"

        # Save PendingAction in DB
        pending_action = pending_action_repository.create_action(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
            action_type=action_type,
            payload=payload_data,
            preview=preview_data,
            expires_at=expires_at,
        )

        preview_data["actionId"] = pending_action.id
        draft_dict = {
            "type": action_type,
            "data": preview_data,
            "confirmed": False,
            "status": "pending",
            "action_id": pending_action.id,
        }

        return pending_action, draft_dict, None

    @staticmethod
    def _apply_updates(action: PendingAction, updates: Optional[Dict[str, Any]]) -> None:
        """Apply optional inline edits submitted by the elder on the draft card before confirmation."""
        if not updates:
            return
        payload = dict(action.payload or {})
        preview = dict(action.preview or {})

        if action.action_type == "medication":
            name = updates.get("name") or updates.get("medicineName")
            if name:
                payload["name"] = str(name).strip()
                preview["name"] = payload["name"]
                preview["medicineName"] = payload["name"]
            if "dosage" in updates and updates["dosage"] is not None:
                dosage = str(updates["dosage"]).strip()
                payload["dosage"] = f"{dosage}mg" if dosage.isdigit() else dosage
                preview["dosage"] = payload["dosage"]
            if "frequency" in updates and updates["frequency"]:
                payload["frequency"] = _normalize_frequency(updates["frequency"])
                preview["frequency"] = payload["frequency"]
            times_val = updates.get("scheduledTimes") if "scheduledTimes" in updates else updates.get("scheduled_times")
            if times_val is not None:
                payload["scheduled_times"] = _normalize_scheduled_times(times_val)
                preview["scheduledTimes"] = payload["scheduled_times"]
            if "instructions" in updates and updates["instructions"]:
                payload["instructions"] = _normalize_instructions(updates["instructions"])
                preview["instructions"] = payload["instructions"]
            if "purpose" in updates and updates["purpose"] is not None:
                payload["purpose"] = str(updates["purpose"]).strip() or "Health maintenance"
                preview["purpose"] = payload["purpose"]
            stock_val = updates.get("currentStock") if "currentStock" in updates else updates.get("current_stock")
            if stock_val is not None:
                payload["current_stock"] = _safe_int(stock_val, payload.get("current_stock", 30))
                preview["currentStock"] = payload["current_stock"]
            if "endDate" in updates or "end_date" in updates:
                raw_end = updates.get("endDate") if "endDate" in updates else updates.get("end_date")
                payload["end_date"] = _normalize_iso_date(raw_end, default_today=False) if raw_end else None
                preview["endDate"] = payload["end_date"]
            doc_val = updates.get("prescribedBy") or updates.get("prescribed_by")
            if doc_val:
                payload["prescribed_by"] = str(doc_val).strip()
                preview["prescribedBy"] = payload["prescribed_by"]

        elif action.action_type == "symptom":
            sym_name = updates.get("symptomName") or updates.get("symptom_name")
            if sym_name:
                payload["symptom_name"] = str(sym_name).strip()
                preview["symptomName"] = payload["symptom_name"]
                preview["regionName"] = payload["symptom_name"]
            raw_reg = updates.get("bodyRegionCode") or updates.get("regionId") or updates.get("region_id") or updates.get("body_region_id")
            if raw_reg:
                norm_reg = _normalize_region_code(raw_reg, payload.get("symptom_name", ""))
                payload["region_id"] = norm_reg
                preview["regionId"] = norm_reg
                preview["bodyRegionCode"] = norm_reg
            sev_val = updates.get("severity") if "severity" in updates else (
                updates.get("painScore") if "painScore" in updates else updates.get("pain_score")
            )
            if sev_val is not None:
                norm_sev = max(0, min(10, int(sev_val)))
                payload["pain_score"] = norm_sev
                preview["severity"] = norm_sev
                preview["painScore"] = norm_sev
            pain_val = updates.get("painType") or updates.get("pain_type")
            if pain_val:
                norm_pain = _normalize_pain_type(pain_val)
                payload["pain_type"] = norm_pain
                preview["painType"] = norm_pain
            onset_val = updates.get("onsetDuration") or updates.get("onset_duration") or updates.get("duration")
            if onset_val is not None:
                payload["onset_duration"] = str(onset_val).strip() or "Today"
                preview["onsetDuration"] = payload["onset_duration"]
                preview["duration"] = payload["onset_duration"]
            if "notes" in updates and updates["notes"] is not None:
                payload["notes"] = str(updates["notes"]).strip() or None
                preview["notes"] = payload["notes"]

        elif action.action_type == "appointment":
            for camel, snake in (
                ("doctorName", "doctor_name"),
                ("specialty", "specialty"),
                ("clinicHospital", "clinic_hospital"),
                ("dateTime", "date_time"),
                ("purpose", "purpose"),
                ("notes", "notes"),
            ):
                val = updates.get(camel) if camel in updates else updates.get(snake)
                if val is not None:
                    payload[snake] = str(val).strip()
                    preview[camel] = payload[snake]
            appt_type = updates.get("type") or updates.get("appointmentType")
            if appt_type:
                payload["type"] = appt_type
                payload["appointment_type"] = appt_type
                preview["type"] = appt_type

        elif action.action_type == "check_in":
            for camel, snake in (("mood", "mood"), ("sleepHours", "sleep_hours"), ("energyLevel", "energy_level"), ("painLevel", "pain_level"), ("notes", "notes")):
                val = updates.get(camel) if camel in updates else updates.get(snake)
                if val is not None:
                    payload[snake] = val
                    preview[camel] = val

        action.payload = payload
        action.preview = preview

    @staticmethod
    def confirm_action(
        db: Session,
        action_id: str,
        user_id: str,
        updates: Optional[Dict[str, Any]] = None,
    ) -> ActionConfirmResponse:
        """
        Executes a pending action upon explicit user confirmation.
        """
        action = pending_action_repository.get_by_id_and_user(db, action_id, user_id)
        if not action:
            foreign_action = pending_action_repository.get(db, action_id)
            if foreign_action:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to confirm this proposed action.",
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Action proposal not found.",
            )

        if action.status == "confirmed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This action proposal has already been confirmed and executed.",
            )
        if action.status in ("cancelled", "executed"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot confirm action proposal because its status is '{action.status}'.",
            )

        now_utc = datetime.now(timezone.utc)
        expires_at = action.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if now_utc > expires_at:
            pending_action_repository.update_status(db, action, status="expired")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This action proposal has expired (15-minute window exceeded). Please request a new draft.",
            )

        ConfirmationManager._apply_updates(action, updates)
        defaults = _get_profile_defaults(db, user_id)

        saved_record_dict: Dict[str, Any] = {}
        result_entity_id: Optional[str] = None
        result_entity_type = action.action_type

        # Route execution to proper domain service
        if action.action_type == "symptom":
            raw_region = action.payload.get("region_id") or action.payload.get("body_region_id") or ""
            symptom_name = action.payload.get("symptom_name") or "Reported Discomfort"
            region_id = _normalize_region_code(raw_region, symptom_hint=symptom_name)
            severity = action.payload.get("pain_score") if action.payload.get("pain_score") is not None else action.payload.get("severity", 5)
            pain_type = _normalize_pain_type(action.payload.get("pain_type"))
            onset_duration = action.payload.get("onset_duration") or "Today"
            notes = action.payload.get("notes")

            symptom_in = SymptomCreateRequest(
                region_id=region_id,
                symptom_name=symptom_name,
                pain_score=int(severity),
                pain_type=pain_type,
                onset_duration=onset_duration,
                notes=notes,
                source="aura_chat",
                verified_by_patient=True,
            )
            created_symptom = symptom_service.record_symptom(
                db=db,
                user_id=user_id,
                data=symptom_in,
                source="aura_chat",
                changed_by="patient",
            )
            result_entity_id = created_symptom.id
            saved_record_dict = created_symptom.model_dump(by_alias=True)

        elif action.action_type == "appointment":
            if action.payload.get("action") == "cancel":
                appt_id = action.payload.get("appointment_id")
                appointment_service.delete_appointment(db, user_id, appt_id)
                result_entity_id = appt_id
                saved_record_dict = {"appointmentId": appt_id, "status": "cancelled"}
            else:
                doctor_name = action.payload.get("doctor_name") or defaults["doctor_name"]
                specialty = action.payload.get("specialty") or "Cardiology"
                clinic_hospital = action.payload.get("clinic_hospital") or defaults["clinic_hospital"]
                date_time = action.payload.get("date_time") or (now_utc + timedelta(days=3)).isoformat()
                type_mode = action.payload.get("type") or action.payload.get("appointment_type") or "in_person"
                purpose = action.payload.get("purpose") or "Follow-up consultation"

                appointment_in = AppointmentCreateRequest(
                    doctor_name=doctor_name,
                    specialty=specialty,
                    clinic_hospital=clinic_hospital,
                    date_time=date_time,
                    type=type_mode,
                    purpose=purpose,
                )
                created_appt = appointment_service.create_appointment(
                    db=db,
                    user_id=user_id,
                    request=appointment_in,
                )
                result_entity_id = created_appt.id
                saved_record_dict = created_appt.model_dump(by_alias=True)

        elif action.action_type == "medication":
            raw_payload = dict(action.payload)
            if not raw_payload.get("start_date"):
                raw_payload["start_date"] = date.today().isoformat()
            if not raw_payload.get("purpose"):
                raw_payload["purpose"] = "Health maintenance"
            if not raw_payload.get("prescribed_by"):
                raw_payload["prescribed_by"] = defaults["doctor_name"]
            med_in = MedicationCreateRequest(**raw_payload)
            created_med = medication_service.create_medication(
                db=db,
                user_id=user_id,
                data=med_in,
            )
            result_entity_id = created_med.id
            saved_record_dict = created_med.model_dump(by_alias=True)

        elif action.action_type == "dose":
            dose_id = action.payload.get("dose_id")
            dose_status = action.payload.get("status", "taken")

            dose = dose_repository.get_by_id_and_user(db, dose_id, user_id) if dose_id else None
            if not dose:
                today_local = medication_service.get_user_now(db, user_id).date().isoformat()
                gen_doses = medication_service.generate_doses_for_date(db, user_id, today_local)
                pending_doses = [d for d in gen_doses if d.status in ("pending", "snoozed")]
                target = pending_doses[0] if pending_doses else (gen_doses[0] if gen_doses else None)
                if not target:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="No matching scheduled dose found to update.",
                    )
                dose_id = target.id

            updated_dose = medication_service.update_dose_status(
                db=db,
                user_id=user_id,
                dose_id=dose_id,
                new_status=dose_status,
            )
            result_entity_id = updated_dose.id
            saved_record_dict = updated_dose.model_dump(by_alias=True)

        elif action.action_type == "check_in":
            checkin_in = CheckInCreateRequest(**action.payload)
            created_checkin = check_in_service.save_checkin(
                db=db,
                user_id=user_id,
                data=checkin_in,
            )
            result_entity_id = created_checkin.id
            saved_record_dict = created_checkin.model_dump(by_alias=True)

        elif action.action_type == "emergency_contact":
            contact_in = EmergencyContactCreateRequest(**action.payload)
            created_contact = emergency_service.create_contact(
                db=db,
                user_id=user_id,
                data=contact_in,
            )
            result_entity_id = created_contact.id
            saved_record_dict = created_contact.model_dump(by_alias=True)

        elif action.action_type == "reminder":
            # Emergency SOS trigger execution
            sos_req = SOSEventCreateRequest(
                notes=action.payload.get("reason", "Aura SOS"),
                triggered_by="Aura Confirmation",
                status="active",
            )
            sos_event = emergency_service.trigger_sos(
                db=db,
                user_id=user_id,
                request=sos_req,
            )
            result_entity_id = sos_event.id
            saved_record_dict = sos_event.model_dump(by_alias=True)

        # Update action status
        pending_action_repository.update_status(
            db=db,
            action=action,
            status="confirmed",
            result_entity_id=result_entity_id,
            result_entity_type=result_entity_type,
            confirmed_at=now_utc,
        )

        # Update linked message (including any inline edits made before confirm)
        if action.message_id:
            msg = message_repository.get(db, action.message_id)
            if msg and msg.structured_draft:
                draft = dict(msg.structured_draft)
                if isinstance(action.preview, dict):
                    merged_data = dict(draft.get("data") or {})
                    merged_data.update(action.preview)
                    draft["data"] = merged_data
                draft["confirmed"] = True
                draft["status"] = "confirmed"
                message_repository.update_structured_draft(db, action.message_id, draft)

        return ActionConfirmResponse(
            action_id=action.id,
            status="confirmed",
            result_entity_id=result_entity_id,
            result_entity_type=result_entity_type,
            saved_record=saved_record_dict,
            message="Action confirmed and saved successfully.",
        )

    @staticmethod
    def cancel_action(db: Session, action_id: str, user_id: str) -> Dict[str, Any]:
        """
        Discards a pending action proposal.
        """
        action = pending_action_repository.get_by_id_and_user(db, action_id, user_id)
        if not action:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Action proposal not found.",
            )

        if action.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Action proposal cannot be cancelled because it is '{action.status}'.",
            )

        pending_action_repository.update_status(db, action, status="cancelled")

        if action.message_id:
            msg = message_repository.get(db, action.message_id)
            if msg and msg.structured_draft:
                draft = dict(msg.structured_draft)
                draft["status"] = "discarded"
                message_repository.update_structured_draft(db, action.message_id, draft)

        return {
            "actionId": action.id,
            "status": "cancelled",
            "message": "Action proposal discarded.",
        }


confirmation_manager = ConfirmationManager()
