import logging
import threading
from datetime import datetime, timezone
from typing import List, Optional
from zoneinfo import ZoneInfo
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.reminder import Notification, Reminder
from app.repositories.reminder_repository import (
    notification_repository,
    reminder_repository,
)
from app.schemas.reminder import (
    NotificationResponse,
    ReminderCreateRequest,
    ReminderResponse,
    ReminderUpdateRequest,
)

logger = logging.getLogger("senior_sathi.reminders")


class ReminderService:
    """
    Timezone-aware reminder and in-app notification engine.
    
    Uses APScheduler with duplicate execution prevention and persistent state
    stored in PostgreSQL / SQLite.
    
    Safety rule: Strictly in-app notifications. Never triggers automated external
    SMS, WhatsApp, or phone calls.
    """

    def __init__(self):
        self._scheduler: Optional[BackgroundScheduler] = None
        self._lock = threading.Lock()
        self._tz = ZoneInfo(settings.TIMEZONE)

    def start_scheduler(self) -> None:
        """Start background scheduler if not already running (thread-safe singleton)."""
        if not settings.SCHEDULER_ENABLED:
            logger.info("APScheduler disabled via configuration.")
            return

        with self._lock:
            if self._scheduler is not None and self._scheduler.running:
                logger.info("APScheduler is already running.")
                return

            try:
                self._scheduler = BackgroundScheduler(timezone=self._tz)
                # Add check job every 60 seconds with single instance coalescence
                self._scheduler.add_job(
                    self._check_and_trigger_due_reminders,
                    trigger="interval",
                    seconds=60,
                    id="senior_sathi_due_checker",
                    replace_existing=True,
                    coalesce=True,
                    max_instances=1,
                )
                self._scheduler.start()
                logger.info("APScheduler started successfully for timezone %s", settings.TIMEZONE)
            except Exception as e:
                logger.error("Failed to start APScheduler: %s", str(e))

    def shutdown_scheduler(self) -> None:
        """Stop background scheduler on application shutdown."""
        with self._lock:
            if self._scheduler is not None and self._scheduler.running:
                try:
                    self._scheduler.shutdown(wait=False)
                    logger.info("APScheduler stopped.")
                except Exception as e:
                    logger.error("Error shutting down scheduler: %s", str(e))
                finally:
                    self._scheduler = None

    def _notification_exists(self, db: Session, user_id: str, source_key: str) -> bool:
        return (
            db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.source_key == source_key)
            .first()
            is not None
        )

    def _check_and_trigger_due_reminders(
        self, db: Optional[Session] = None, now_override: Optional[datetime] = None
    ) -> None:
        """
        Background task executed every 60 seconds.

        Evaluates:
        1. Non-medication custom reminders matching user local time & weekday.
        2. Active medication schedules & Dose rows in each elder's timezone
           (respecting is_active, start_date/end_date, snoozed_until, and missed rollover),
           with strict idempotency via source_key so restarts never duplicate alerts or
           auto-mark doses as taken.
        """
        from app.models.medication import Dose
        from app.models.user import User
        from app.services.medication_service import (
            _is_medication_valid_on_date,
            _minutes_from_hhmm,
            format_time_12h,
            medication_service,
        )

        session = db or SessionLocal()
        close_on_finish = db is None
        try:
            active_reminders = reminder_repository.list_all_active(session)
            for rem in active_reminders:
                # Medication reminders are evaluated with full clinical validation against Dose rows below
                if rem.reminder_type == "medication" and rem.medication_id:
                    continue

                user_tz = medication_service.get_user_timezone(session, rem.user_id)
                now_tz = now_override.astimezone(user_tz) if now_override else datetime.now(user_tz)
                current_time = now_tz.strftime("%H:%M")
                current_weekday = now_tz.weekday()

                if rem.scheduled_time != current_time:
                    continue
                if rem.days_of_week is not None and current_weekday not in rem.days_of_week:
                    continue

                source_key = f"rem:{rem.id}:{now_tz.date().isoformat()}:{current_time}"
                if self._notification_exists(session, rem.user_id, source_key):
                    continue

                if rem.last_triggered_at:
                    last_utc = (
                        rem.last_triggered_at
                        if rem.last_triggered_at.tzinfo
                        else rem.last_triggered_at.replace(tzinfo=timezone.utc)
                    )
                    rem_last_tz = last_utc.astimezone(user_tz)
                    if (
                        rem_last_tz.date() == now_tz.date()
                        and rem_last_tz.strftime("%H:%M") == current_time
                    ):
                        continue

                priority = "high" if rem.reminder_type in ("medication", "appointment") else "normal"
                notif = Notification(
                    user_id=rem.user_id,
                    title=f"Reminder: {rem.title}",
                    message=f"Scheduled notification for {rem.scheduled_time}: {rem.title}.",
                    category="reminder",
                    priority=priority,
                    is_read=False,
                    action_url=f"/{rem.reminder_type}s" if rem.reminder_type != "custom" else None,
                    source_key=source_key,
                )
                session.add(notif)
                rem.last_triggered_at = datetime.now(timezone.utc)

            # Evaluate per-user active medication doses cleanly
            active_users = session.query(User).filter(User.is_active == True).all()
            now_utc = now_override.astimezone(timezone.utc) if now_override else datetime.now(timezone.utc)

            for user in active_users:
                user_tz = medication_service.get_user_timezone(session, user.id)
                now_tz = now_override.astimezone(user_tz) if now_override else datetime.now(user_tz)
                today_str = now_tz.date().isoformat()
                now_mins = now_tz.hour * 60 + now_tz.minute

                # Mark past un-taken pending/snoozed doses as 'missed' (never auto-taken)
                session.query(Dose).filter(
                    Dose.user_id == user.id,
                    Dose.dose_date < today_str,
                    Dose.status.in_(["pending", "snoozed"]),
                ).update({"status": "missed"}, synchronize_session=False)

                doses = medication_service.generate_doses_for_date(session, user_id=user.id, target_date=today_str)
                for dose in doses:
                    med = dose.medication
                    if not _is_medication_valid_on_date(med, today_str):
                        continue
                    if dose.status not in ("pending", "snoozed"):
                        continue

                    sched_mins = _minutes_from_hhmm(dose.scheduled_time)
                    if sched_mins > now_mins:
                        continue

                    if dose.status == "snoozed" and getattr(dose, "snoozed_until", None):
                        snz = dose.snoozed_until
                        if snz.tzinfo is None:
                            snz = snz.replace(tzinfo=timezone.utc)
                        if now_utc < snz:
                            continue

                    source_key = f"dose:{dose.id}:{dose.dose_date}:snooze:{int(getattr(dose, 'snooze_count', 0) or 0)}"
                    if self._notification_exists(session, user.id, source_key):
                        continue

                    instr_label = dose.instructions.replace("_", " ")
                    time_label = format_time_12h(dose.scheduled_time)
                    notif = Notification(
                        user_id=user.id,
                        title=f"Time to Take Your Medicine: {med.name}",
                        message=(
                            f"Take {med.name} ({dose.dosage}) scheduled at {time_label} ({instr_label})."
                        ),
                        category="reminder",
                        priority="high",
                        is_read=False,
                        action_url="/medications",
                        source_key=source_key,
                    )
                    session.add(notif)

                    if dose.schedule_id:
                        linked_rem = (
                            session.query(Reminder)
                            .filter(Reminder.schedule_id == dose.schedule_id)
                            .first()
                        )
                        if linked_rem:
                            linked_rem.last_triggered_at = now_utc

            session.commit()
        except Exception as e:
            logger.error("Error processing scheduled reminders: %s", str(e))
            session.rollback()
        finally:
            if close_on_finish:
                session.close()

    def list_reminders(
        self, db: Session, user_id: str, is_active: Optional[bool] = None
    ) -> List[ReminderResponse]:
        """Fetch reminders for authenticated elder."""
        reminders = reminder_repository.list_by_user(db, user_id=user_id, is_active=is_active)
        return [ReminderResponse.from_orm_model(r) for r in reminders]

    def create_reminder(
        self, db: Session, user_id: str, data: ReminderCreateRequest
    ) -> ReminderResponse:
        """Create a new customized or clinical in-app reminder."""
        rem = Reminder(
            user_id=user_id,
            reminder_type=data.reminder_type,
            title=data.title,
            scheduled_time=data.scheduled_time,
            days_of_week=data.days_of_week,
            is_active=data.is_active,
        )
        db.add(rem)
        db.commit()
        db.refresh(rem)
        return ReminderResponse.from_orm_model(rem)

    def update_reminder(
        self, db: Session, user_id: str, reminder_id: str, data: ReminderUpdateRequest
    ) -> ReminderResponse:
        """Update an existing reminder ensuring user isolation."""
        rem = reminder_repository.get_by_id_and_user(db, reminder_id=reminder_id, user_id=user_id)
        if not rem:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reminder not found or access denied.",
            )
        if data.title is not None:
            rem.title = data.title
        if data.scheduled_time is not None:
            rem.scheduled_time = data.scheduled_time
        if data.days_of_week is not None:
            rem.days_of_week = data.days_of_week
        if data.is_active is not None:
            rem.is_active = data.is_active

        db.commit()
        db.refresh(rem)
        return ReminderResponse.from_orm_model(rem)

    def delete_reminder(self, db: Session, user_id: str, reminder_id: str) -> None:
        """Delete an existing reminder ensuring user isolation."""
        rem = reminder_repository.get_by_id_and_user(db, reminder_id=reminder_id, user_id=user_id)
        if not rem:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reminder not found or access denied.",
            )
        db.delete(rem)
        db.commit()

    def list_notifications(
        self, db: Session, user_id: str, is_read: Optional[bool] = None, limit: int = 50
    ) -> List[NotificationResponse]:
        """Fetch in-app notifications for authenticated elder."""
        notifications = notification_repository.list_by_user(
            db, user_id=user_id, is_read=is_read, limit=limit
        )
        return [NotificationResponse.from_orm_model(n) for n in notifications]

    def update_notification(
        self, db: Session, user_id: str, notification_id: str, is_read: bool = True
    ) -> NotificationResponse:
        """Mark in-app notification as read."""
        notif = notification_repository.get_by_id_and_user(
            db, notification_id=notification_id, user_id=user_id
        )
        if not notif:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found or access denied.",
            )
        notif.is_read = is_read
        db.commit()
        db.refresh(notif)
        return NotificationResponse.from_orm_model(notif)


reminder_service = ReminderService()
