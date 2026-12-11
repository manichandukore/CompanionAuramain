from datetime import date as dt_date, datetime, time, timedelta, timezone
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.medication import Dose, Medication, Schedule
from app.models.reminder import Notification, Reminder
from app.models.user import User
from app.repositories.medication_repository import (
    dose_repository,
    medication_repository,
    schedule_repository,
)
from app.repositories.reminder_repository import notification_repository, reminder_repository
from app.schemas.medication import (
    AdherenceSummaryResponse,
    DoseResponse,
    DueMedicationReminderResponse,
    MedicationCreateRequest,
    MedicationResponse,
    MedicationUpdateRequest,
    RefillEstimate,
)


def format_time_12h(hhmm: str) -> str:
    """Format 'HH:MM' into human-friendly '09:00 AM' / '08:00 PM'."""
    try:
        hour, minute = [int(p) for p in hhmm.split(":")[:2]]
        suffix = "AM" if hour < 12 else "PM"
        display_hour = hour % 12 or 12
        return f"{display_hour}:{minute:02d} {suffix}"
    except Exception:
        return hhmm


def _minutes_from_hhmm(hhmm: str) -> int:
    try:
        parts = hhmm.split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return 0


def _is_medication_valid_on_date(med: Medication, target_date: str) -> bool:
    if not med or not med.is_active:
        return False
    if med.start_date and med.start_date > target_date:
        return False
    if med.end_date and med.end_date < target_date:
        return False
    return True


def get_slot_for_time(time_str: str) -> str:
    """Map 24-hour time HH:MM to diurnal slot."""
    try:
        parts = time_str.split(":")
        hour = int(parts[0])
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"
    except Exception:
        return "morning"


class MedicationService:
    """
    Core medication management service for Senior Sathi.
    
    Provides:
    - Prescription catalog with diurnal schedule generation
    - Stock tracking with deterministic refill estimation
    - Clinical medication adherence calculation using MAR
    - Dose status management (taken, missed, skipped, pending)
    """

    def get_user_timezone(self, db: Session, user_id: str) -> ZoneInfo:
        """Resolve configured timezone for the elder (defaulting to Asia/Kolkata)."""
        tz_name = settings.TIMEZONE or "Asia/Kolkata"
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.profile and getattr(user.profile, "timezone", None):
            tz_name = user.profile.timezone
        try:
            return ZoneInfo(tz_name)
        except Exception:
            try:
                return ZoneInfo(settings.TIMEZONE or "Asia/Kolkata")
            except Exception:
                return ZoneInfo("UTC")

    def get_user_now(self, db: Session, user_id: str) -> datetime:
        """Return timezone-aware current datetime in the elder's local timezone."""
        return datetime.now(self.get_user_timezone(db, user_id))

    def _get_default_snooze_minutes(self, db: Session, user_id: str) -> int:
        user = db.query(User).filter(User.id == user_id).first()
        if user and user.profile and getattr(user.profile, "snooze_interval_minutes", None):
            return max(1, int(user.profile.snooze_interval_minutes))
        return 10

    def _sync_medication_reminders_and_today_doses(self, db: Session, med: Medication) -> None:
        """Reconcile reminder rows and today's un-taken pending/snoozed doses when a medicine changes."""
        db.query(Reminder).filter(Reminder.medication_id == med.id).delete(synchronize_session=False)

        today_str = self.get_user_now(db, med.user_id).date().isoformat()
        # Drop any pending/snoozed doses for today whose schedule was deleted or if med became inactive/out-of-range
        active_sched_ids = {s.id for s in med.schedules if s.is_active}
        existing_today_doses = (
            db.query(Dose)
            .filter(
                Dose.medication_id == med.id,
                Dose.dose_date == today_str,
                Dose.status.in_(["pending", "snoozed"]),
            )
            .all()
        )
        valid_today = _is_medication_valid_on_date(med, today_str)
        for d in existing_today_doses:
            if not valid_today or d.schedule_id not in active_sched_ids:
                db.delete(d)
            else:
                d.dosage = med.dosage
                d.instructions = med.instructions

        if med.is_active:
            for sched in med.schedules:
                if not sched.is_active:
                    continue
                rem = Reminder(
                    user_id=med.user_id,
                    medication_id=med.id,
                    schedule_id=sched.id,
                    reminder_type="medication",
                    title=f"Take {med.name} ({med.dosage})",
                    dosage=med.dosage,
                    instructions=med.instructions,
                    scheduled_time=sched.scheduled_time,
                    days_of_week=None,
                    is_active=True,
                )
                db.add(rem)

        db.commit()

    def calculate_refill_estimate(self, med: Medication, schedules: List[Schedule]) -> RefillEstimate:
        """
        Calculate deterministic refill estimate based on stock count and daily schedule frequency.
        
        Formula:
        - doses_per_day = max(1, count(active_schedules))
        - days_remaining = current_stock // doses_per_day
        - run_out_date = today + days_remaining
        - refill_date = date when stock reaches refill_threshold
        """
        doses_per_day = max(1, len([s for s in schedules if s.is_active]))
        current_stock = max(0, med.current_stock)
        threshold = max(0, med.refill_threshold)

        days_remaining = current_stock // doses_per_day
        today = dt_date.today()
        run_out_date = (today + timedelta(days=days_remaining)).isoformat()

        days_until_refill = max(0, current_stock - threshold) // doses_per_day
        refill_date = (today + timedelta(days=days_until_refill)).isoformat()

        if current_stock == 0:
            urgency = "out_of_stock"
        elif current_stock <= threshold:
            urgency = "refill_urgent"
        else:
            urgency = "adequate"

        return RefillEstimate(
            doses_per_day=doses_per_day,
            days_remaining=days_remaining,
            run_out_date=run_out_date,
            refill_date=refill_date,
            urgency=urgency,
            is_low_stock=(current_stock <= threshold),
        )

    def calculate_adherence(
        self, db: Session, user_id: str, days: int = 30, medication_id: Optional[str] = None
    ) -> AdherenceSummaryResponse:
        """
        Calculate clinical Medication Adherence Ratio (MAR) over the given time window.
        
        Documented Consistent Formula:
        Adherence Rate (%) = (Taken Doses / Total Eligible Evaluated Doses) * 100
        
        Where:
        - Eligible Doses = Taken + Missed + Skipped + Past Overdue Pending Doses
        - Future pending doses on today or future dates are excluded so elders are not penalized.
        - If no eligible doses are scheduled, adherence defaults to 100.0%.
        """
        today_str = dt_date.today().isoformat()
        start_date = (dt_date.today() - timedelta(days=days)).isoformat()

        counts = dose_repository.count_by_status(
            db, user_id=user_id, start_date=start_date, end_date=today_str, medication_id=medication_id
        )

        taken = counts["taken"]
        missed = counts["missed"]
        skipped = counts["skipped"]
        # Pending doses: check how many past pending exist
        past_pending_query = db.query(Dose).filter(
            Dose.user_id == user_id,
            Dose.status == "pending",
            Dose.dose_date < today_str,
            Dose.dose_date >= start_date,
        )
        if medication_id:
            past_pending_query = past_pending_query.filter(Dose.medication_id == medication_id)
        past_pending = past_pending_query.count()

        eligible_total = taken + missed + skipped + past_pending
        if eligible_total == 0:
            rate = 100.0
        else:
            rate = round((taken / eligible_total) * 100.0, 1)

        return AdherenceSummaryResponse(
            total_scheduled=taken + missed + skipped + counts["pending"],
            taken_count=taken,
            missed_count=missed,
            skipped_count=skipped,
            pending_count=counts["pending"],
            adherence_rate=rate,
            formula="MAR = (Taken Doses / (Taken + Missed + Skipped + Past Overdue Doses)) * 100",
            period_start=start_date,
            period_end=today_str,
        )

    def generate_doses_for_date(self, db: Session, user_id: str, target_date: str) -> List[Dose]:
        """
        Generate scheduled dose occurrences for all active medications on target_date.
        Prevents duplicates by checking existing (user_id, medication_id, schedule_id, dose_date).
        """
        active_schedules = schedule_repository.list_active_by_user(db, user_id=user_id)
        created_doses = []

        for sched in active_schedules:
            med = sched.medication
            if not med or not med.is_active:
                continue

            # Check validity dates
            if med.start_date > target_date:
                continue
            if med.end_date and med.end_date < target_date:
                continue

            # Check if dose occurrence already exists
            existing = dose_repository.get_existing_dose(
                db,
                user_id=user_id,
                medication_id=med.id,
                schedule_id=sched.id,
                dose_date=target_date,
            )
            if not existing:
                new_dose = Dose(
                    user_id=user_id,
                    medication_id=med.id,
                    schedule_id=sched.id,
                    dosage=sched.dosage_amount or med.dosage,
                    scheduled_time=sched.scheduled_time,
                    scheduled_slot=sched.scheduled_slot,
                    instructions=med.instructions,
                    status="pending",
                    dose_date=target_date,
                )
                db.add(new_dose)
                created_doses.append(new_dose)

        if created_doses:
            db.commit()

        # Update any overdue doses to 'missed' if past scheduled day (NEVER auto-mark taken)
        today_str = self.get_user_now(db, user_id).date().isoformat()
        if target_date < today_str:
            db.query(Dose).filter(
                Dose.user_id == user_id,
                Dose.dose_date == target_date,
                Dose.status.in_(["pending", "snoozed"]),
            ).update({"status": "missed"}, synchronize_session=False)
            db.commit()

        doses = dose_repository.list_by_user_and_date(db, user_id=user_id, dose_date=target_date)
        return [
            d
            for d in doses
            if _is_medication_valid_on_date(d.medication, target_date) or d.status in ("taken", "missed", "skipped")
        ]

    def list_medications(self, db: Session, user_id: str, is_active: Optional[bool] = None) -> List[MedicationResponse]:
        """List medications for elder with schedule times and refill estimates."""
        meds = medication_repository.list_by_user(db, user_id=user_id, is_active=is_active)
        responses = []
        for m in meds:
            schedules = m.schedules
            times = sorted([s.scheduled_time for s in schedules if s.is_active])
            refill_est = self.calculate_refill_estimate(m, schedules)
            adh = self.calculate_adherence(db, user_id=user_id, days=30, medication_id=m.id).adherence_rate
            responses.append(
                MedicationResponse.from_orm_model(
                    m, scheduled_times=times, refill_est=refill_est, adherence=adh
                )
            )
        return responses

    def get_medication(self, db: Session, user_id: str, medication_id: str) -> MedicationResponse:
        """Fetch a single medication ensuring elder ownership."""
        med = medication_repository.get_by_id_and_user(db, medication_id=medication_id, user_id=user_id)
        if not med:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication record not found or access denied.",
            )
        schedules = med.schedules
        times = sorted([s.scheduled_time for s in schedules if s.is_active])
        refill_est = self.calculate_refill_estimate(med, schedules)
        adh = self.calculate_adherence(db, user_id=user_id, days=30, medication_id=med.id).adherence_rate
        return MedicationResponse.from_orm_model(
            med, scheduled_times=times, refill_est=refill_est, adherence=adh
        )

    def create_medication(
        self, db: Session, user_id: str, data: MedicationCreateRequest
    ) -> MedicationResponse:
        """Create a new medication, generate diurnal schedules, seed today's doses, and configure reminders."""
        med = Medication(
            user_id=user_id,
            name=data.name,
            dosage=data.dosage,
            form=data.form,
            frequency=data.frequency,
            instructions=data.instructions,
            purpose=data.purpose,
            prescribed_by=data.prescribed_by,
            start_date=data.start_date,
            end_date=data.end_date,
            current_stock=data.current_stock,
            refill_threshold=data.refill_threshold,
            color_tag=data.color_tag or "#247C83",
            notes=data.notes,
            is_active=True,
        )
        db.add(med)
        db.flush()

        # Create Schedule entries
        schedules = []
        for t in data.scheduled_times:
            slot = get_slot_for_time(t)
            sched = Schedule(
                medication_id=med.id,
                user_id=user_id,
                scheduled_time=t,
                scheduled_slot=slot,
                dosage_amount=data.dosage,
                is_active=True,
            )
            db.add(sched)
            schedules.append(sched)
            db.flush()

            # Create corresponding in-app reminder
            rem = Reminder(
                user_id=user_id,
                medication_id=med.id,
                schedule_id=sched.id,
                reminder_type="medication",
                title=f"Take {med.name} ({med.dosage})",
                dosage=med.dosage,
                instructions=med.instructions,
                scheduled_time=t,
                days_of_week=None,  # Every day
                is_active=True,
            )
            db.add(rem)

        db.commit()
        db.refresh(med)

        # Generate doses for today if within start..end range
        today_str = self.get_user_now(db, user_id).date().isoformat()
        if _is_medication_valid_on_date(med, today_str):
            self.generate_doses_for_date(db, user_id=user_id, target_date=today_str)

        # Refill alert if stock is already at/below threshold
        if med.current_stock <= med.refill_threshold:
            notif = Notification(
                user_id=user_id,
                title=f"Refill Alert: {med.name}",
                message=f"{med.name} stock is low ({med.current_stock} remaining). Please request a refill.",
                category="alert",
                priority="high",
                is_read=False,
                action_url="/medications",
            )
            db.add(notif)
            db.commit()

        times = sorted(data.scheduled_times)
        refill_est = self.calculate_refill_estimate(med, schedules)
        return MedicationResponse.from_orm_model(
            med, scheduled_times=times, refill_est=refill_est, adherence=100.0
        )

    def update_medication(
        self, db: Session, user_id: str, medication_id: str, data: MedicationUpdateRequest
    ) -> MedicationResponse:
        """Update medication attributes, schedules, and stock."""
        med = medication_repository.get_by_id_and_user(db, medication_id=medication_id, user_id=user_id)
        if not med:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication record not found or access denied.",
            )

        if data.name is not None:
            med.name = data.name
        if data.dosage is not None:
            med.dosage = data.dosage
        if data.form is not None:
            med.form = data.form
        if data.frequency is not None:
            med.frequency = data.frequency
        if data.instructions is not None:
            med.instructions = data.instructions
        if data.purpose is not None:
            med.purpose = data.purpose
        if data.prescribed_by is not None:
            med.prescribed_by = data.prescribed_by
        if data.start_date is not None:
            med.start_date = data.start_date
        if data.end_date is not None:
            med.end_date = data.end_date
        if data.current_stock is not None:
            med.current_stock = data.current_stock
        if data.refill_threshold is not None:
            med.refill_threshold = data.refill_threshold
        if data.color_tag is not None:
            med.color_tag = data.color_tag
        if data.notes is not None:
            med.notes = data.notes
        if data.is_active is not None:
            med.is_active = data.is_active

        # Update schedules if provided
        if data.scheduled_times is not None:
            schedule_repository.delete_by_medication(db, medication_id=med.id)
            for t in sorted(list(set(data.scheduled_times))):
                slot = get_slot_for_time(t)
                sched = Schedule(
                    medication_id=med.id,
                    user_id=user_id,
                    scheduled_time=t,
                    scheduled_slot=slot,
                    dosage_amount=med.dosage,
                    is_active=True,
                )
                db.add(sched)

        db.commit()
        db.refresh(med)
        self._sync_medication_reminders_and_today_doses(db, med)
        db.refresh(med)

        schedules = med.schedules
        times = sorted([s.scheduled_time for s in schedules if s.is_active])
        refill_est = self.calculate_refill_estimate(med, schedules)
        adh = self.calculate_adherence(db, user_id=user_id, days=30, medication_id=med.id).adherence_rate
        return MedicationResponse.from_orm_model(
            med, scheduled_times=times, refill_est=refill_est, adherence=adh
        )

    def delete_medication(self, db: Session, user_id: str, medication_id: str) -> None:
        """Delete medication and all associated schedules, doses, and linked reminders."""
        med = medication_repository.get_by_id_and_user(db, medication_id=medication_id, user_id=user_id)
        if not med:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication record not found or access denied.",
            )
        db.query(Reminder).filter(Reminder.medication_id == med.id).delete(synchronize_session=False)
        db.delete(med)
        db.commit()

    def get_doses(
        self,
        db: Session,
        user_id: str,
        date_str: Optional[str] = None,
        medication_id: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> List[DoseResponse]:
        """Retrieve dose occurrences for a given date (defaults to today in elder's timezone) or list with filters."""
        local_today = self.get_user_now(db, user_id).date().isoformat()
        target_date = local_today if (not date_str or date_str == "today") else date_str

        doses = self.generate_doses_for_date(db, user_id=user_id, target_date=target_date)
        if medication_id:
            doses = [d for d in doses if d.medication_id == medication_id]
        if status_filter:
            doses = [d for d in doses if d.status == status_filter]

        return [DoseResponse.from_orm_model(d) for d in doses]

    def update_dose_status(
        self,
        db: Session,
        user_id: str,
        dose_id: str,
        new_status: str,
        taken_at_str: Optional[str] = None,
    ) -> DoseResponse:
        """
        Update dose adherence status ('taken', 'missed', 'skipped', 'pending', 'snoozed').

        Inventory and clinical adherence rules:
        - Marking 'taken' decrements current_stock by 1, clears snooze timer, and checks refill threshold.
        - Transitioning away from 'taken' restores stock by 1.
        """
        dose = dose_repository.get_by_id_and_user(db, dose_id=dose_id, user_id=user_id)
        if not dose:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication dose not found or access denied.",
            )

        old_status = dose.status
        med = dose.medication

        if new_status == "taken" and old_status != "taken":
            dose.status = "taken"
            dose.snoozed_until = None
            if taken_at_str:
                try:
                    dose.taken_at = datetime.fromisoformat(taken_at_str.replace("Z", "+00:00"))
                except Exception:
                    dose.taken_at = datetime.now(timezone.utc)
            else:
                dose.taken_at = datetime.now(timezone.utc)

            if med and med.current_stock > 0:
                med.current_stock -= 1
                if med.current_stock <= med.refill_threshold:
                    notif = Notification(
                        user_id=user_id,
                        title=f"Refill Reminder: {med.name}",
                        message=f"{med.name} stock has reached {med.current_stock} doses. Please order a refill.",
                        category="alert",
                        priority="high",
                        is_read=False,
                        action_url="/medications",
                    )
                    db.add(notif)

        elif old_status == "taken" and new_status != "taken":
            dose.status = new_status
            dose.taken_at = None
            if new_status != "snoozed":
                dose.snoozed_until = None
            if med:
                med.current_stock += 1

        else:
            dose.status = new_status
            if new_status != "taken":
                dose.taken_at = None
            if new_status != "snoozed":
                dose.snoozed_until = None

        db.commit()
        db.refresh(dose)
        return DoseResponse.from_orm_model(dose)

    def snooze_dose(
        self,
        db: Session,
        user_id: str,
        dose_id: str,
        minutes: Optional[int] = None,
    ) -> DoseResponse:
        """Snooze a pending or overdue dose for N minutes without auto-marking taken."""
        dose = dose_repository.get_by_id_and_user(db, dose_id=dose_id, user_id=user_id)
        if not dose:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medication dose not found or access denied.",
            )
        if dose.status == "taken":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This dose has already been marked as taken.",
            )

        snooze_mins = minutes if minutes is not None else self._get_default_snooze_minutes(db, user_id)
        dose.status = "snoozed"
        dose.snoozed_until = datetime.now(timezone.utc) + timedelta(minutes=snooze_mins)
        dose.snooze_count = int(getattr(dose, "snooze_count", 0) or 0) + 1
        db.commit()
        db.refresh(dose)
        return DoseResponse.from_orm_model(dose)

    def get_due_reminders(self, db: Session, user_id: str) -> List[DueMedicationReminderResponse]:
        """Return currently due, overdue, or snooze-elapsed active doses for the elder in their local timezone."""
        local_now = self.get_user_now(db, user_id)
        today_str = local_now.date().isoformat()
        now_mins = local_now.hour * 60 + local_now.minute
        now_utc = datetime.now(timezone.utc)
        default_snooze = self._get_default_snooze_minutes(db, user_id)

        doses = self.generate_doses_for_date(db, user_id=user_id, target_date=today_str)
        due_list: List[DueMedicationReminderResponse] = []

        for d in doses:
            if not _is_medication_valid_on_date(d.medication, today_str):
                continue
            if d.status not in ("pending", "snoozed"):
                continue

            sched_mins = _minutes_from_hhmm(d.scheduled_time)
            if sched_mins > now_mins:
                continue

            if d.status == "snoozed" and getattr(d, "snoozed_until", None):
                snz = d.snoozed_until
                if snz.tzinfo is None:
                    snz = snz.replace(tzinfo=timezone.utc)
                if now_utc < snz:
                    continue

            mins_overdue = max(0, now_mins - sched_mins)
            due_list.append(
                DueMedicationReminderResponse(
                    dose_id=d.id,
                    medication_id=d.medication_id,
                    medication_name=d.medication.name if d.medication else "Medication",
                    dosage=d.dosage,
                    scheduled_time=d.scheduled_time,
                    scheduled_slot=d.scheduled_slot,
                    instructions=d.instructions,
                    status=d.status,
                    dose_date=d.dose_date,
                    snoozed_until=d.snoozed_until.isoformat() if getattr(d, "snoozed_until", None) else None,
                    snooze_count=int(getattr(d, "snooze_count", 0) or 0),
                    is_overdue=(mins_overdue > 5),
                    minutes_overdue=mins_overdue,
                    default_snooze_minutes=default_snooze,
                )
            )

        return sorted(due_list, key=lambda r: r.scheduled_time)

    def get_schedule_intelligence(
        self,
        db: Session,
        user_id: str,
        target_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Compute complete deterministic medication schedule intelligence strictly from database records.
        Guarantees exact times, dosages, counts, and tomorrow preview without fabricated medications.
        """
        local_now = self.get_user_now(db, user_id)
        today_str = local_now.date().isoformat()
        tomorrow_str = (local_now.date() + timedelta(days=1)).isoformat()
        focus_date = today_str if (not target_date or target_date == "today") else (
            tomorrow_str if target_date == "tomorrow" else target_date
        )
        now_mins = local_now.hour * 60 + local_now.minute

        today_doses = self.generate_doses_for_date(db, user_id=user_id, target_date=today_str)
        active_today = [
            d for d in today_doses if _is_medication_valid_on_date(d.medication, today_str) or d.status in ("taken", "missed", "skipped")
        ]

        # Preview tomorrow's schedule deterministically from active schedules without prematurely persisting missed states
        tomorrow_schedules = schedule_repository.list_active_by_user(db, user_id=user_id)
        tomorrow_items: List[Dict[str, Any]] = []
        for sched in tomorrow_schedules:
            med = sched.medication
            if _is_medication_valid_on_date(med, tomorrow_str):
                tomorrow_items.append(
                    {
                        "medicationId": med.id,
                        "medicationName": med.name,
                        "dosage": sched.dosage_amount or med.dosage,
                        "scheduledTime": sched.scheduled_time,
                        "scheduledTimeFormatted": format_time_12h(sched.scheduled_time),
                        "scheduledSlot": sched.scheduled_slot,
                        "instructions": med.instructions.replace("_", " "),
                        "status": "scheduled",
                        "date": tomorrow_str,
                    }
                )
        tomorrow_items.sort(key=lambda x: x["scheduledTime"])

        def _serialize_dose(d: Dose) -> Dict[str, Any]:
            return {
                "id": d.id,
                "medicationId": d.medication_id,
                "medicationName": d.medication.name if d.medication else "Medication",
                "dosage": d.dosage,
                "scheduledTime": d.scheduled_time,
                "scheduledTimeFormatted": format_time_12h(d.scheduled_time),
                "scheduledSlot": d.scheduled_slot,
                "instructions": d.instructions.replace("_", " "),
                "status": d.status,
                "takenAt": d.taken_at.isoformat() if d.taken_at else None,
                "snoozedUntil": d.snoozed_until.isoformat() if getattr(d, "snoozed_until", None) else None,
                "date": d.dose_date,
            }

        today_serialized = [_serialize_dose(d) for d in active_today]
        taken_today = [d for d in today_serialized if d["status"] == "taken"]
        missed_today = [d for d in today_serialized if d["status"] == "missed"]
        due_now_today = [
            d for d in today_serialized
            if d["status"] in ("pending", "snoozed") and _minutes_from_hhmm(d["scheduledTime"]) <= now_mins
        ]
        upcoming_today = [
            d for d in today_serialized
            if d["status"] in ("pending", "snoozed") and _minutes_from_hhmm(d["scheduledTime"]) > now_mins
        ]

        if focus_date == tomorrow_str:
            focus_doses = tomorrow_items
        elif focus_date != today_str:
            focus_raw = self.generate_doses_for_date(db, user_id=user_id, target_date=focus_date)
            focus_doses = [_serialize_dose(d) for d in focus_raw]
        else:
            focus_doses = today_serialized

        # Determine next medicine cleanly: due/overdue un-taken dose first, then upcoming today, else first tomorrow
        next_medicine = None
        next_medicine_source = "none"
        if due_now_today:
            next_medicine = due_now_today[0]
            next_medicine_source = "due_now"
        elif upcoming_today:
            next_medicine = upcoming_today[0]
            next_medicine_source = "upcoming_today"
        elif tomorrow_items:
            next_medicine = tomorrow_items[0]
            next_medicine_source = "tomorrow"

        # Compose concise spoken-friendly plain-English factual summary
        if not today_serialized and not tomorrow_items:
            spoken_summary = "You don't have any upcoming medicines scheduled right now."
        elif next_medicine_source == "due_now":
            spoken_summary = (
                f"Your {next_medicine['medicationName']} ({next_medicine['dosage']}) was scheduled for "
                f"{next_medicine['scheduledTimeFormatted']} ({next_medicine['instructions']}) and is still waiting to be taken."
            )
        elif next_medicine_source == "upcoming_today":
            spoken_summary = (
                f"Your next medicine today is {next_medicine['medicationName']} ({next_medicine['dosage']}) "
                f"at {next_medicine['scheduledTimeFormatted']} ({next_medicine['instructions']})."
            )
        elif next_medicine_source == "tomorrow":
            spoken_summary = (
                f"You have completed today's remaining pending doses. Your next medicine is tomorrow at "
                f"{next_medicine['scheduledTimeFormatted']}: {next_medicine['medicationName']} ({next_medicine['dosage']}, {next_medicine['instructions']})."
            )
        else:
            spoken_summary = "You don't have any upcoming medicines scheduled right now."

        return {
            "timezone": str(self.get_user_timezone(db, user_id)),
            "today": today_str,
            "tomorrow": tomorrow_str,
            "focusDate": focus_date,
            "currentTime": local_now.strftime("%H:%M"),
            "currentTimeFormatted": format_time_12h(local_now.strftime("%H:%M")),
            "nextMedicine": next_medicine,
            "nextMedicineSource": next_medicine_source,
            "spokenSummary": spoken_summary,
            "dueNow": due_now_today,
            "upcomingToday": upcoming_today,
            "takenToday": taken_today,
            "missedToday": missed_today,
            "todayDoses": today_serialized,
            "tomorrowDoses": tomorrow_items,
            "focusDoses": focus_doses,
        }


medication_service = MedicationService()

