from typing import Any, List, Optional
from sqlalchemy.orm import Session
from app.models.reminder import Notification, Reminder
from app.repositories.base import BaseRepository


class ReminderRepository(BaseRepository[Reminder, Any, Any]):
    def __init__(self):
        super().__init__(Reminder)

    def get_by_id_and_user(self, db: Session, reminder_id: str, user_id: str) -> Optional[Reminder]:
        return (
            db.query(Reminder)
            .filter(Reminder.id == reminder_id, Reminder.user_id == user_id)
            .first()
        )

    def list_by_user(self, db: Session, user_id: str, is_active: Optional[bool] = None) -> List[Reminder]:
        query = db.query(Reminder).filter(Reminder.user_id == user_id)
        if is_active is not None:
            query = query.filter(Reminder.is_active == is_active)
        return query.order_by(Reminder.scheduled_time.asc()).all()

    def list_all_active(self, db: Session) -> List[Reminder]:
        return db.query(Reminder).filter(Reminder.is_active == True).all()


class NotificationRepository(BaseRepository[Notification, Any, Any]):
    def __init__(self):
        super().__init__(Notification)

    def get_by_id_and_user(self, db: Session, notification_id: str, user_id: str) -> Optional[Notification]:
        return (
            db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == user_id)
            .first()
        )

    def list_by_user(
        self, db: Session, user_id: str, is_read: Optional[bool] = None, limit: int = 50
    ) -> List[Notification]:
        query = db.query(Notification).filter(Notification.user_id == user_id)
        if is_read is not None:
            query = query.filter(Notification.is_read == is_read)
        return query.order_by(Notification.created_at.desc()).limit(limit).all()


reminder_repository = ReminderRepository()
notification_repository = NotificationRepository()

