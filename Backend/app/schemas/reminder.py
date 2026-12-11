from datetime import datetime
from typing import Any, List, Literal, Optional
from pydantic import Field
from app.schemas.base import CamelModel

ReminderType = Literal["medication", "check_in", "appointment", "water", "custom"]
NotificationCategory = Literal["alert", "reminder", "system", "sos"]
NotificationPriority = Literal["low", "normal", "high", "urgent"]


class ReminderCreateRequest(CamelModel):
    reminder_type: ReminderType = "custom"
    title: str = Field(..., min_length=2, max_length=180, description="Reminder description")
    scheduled_time: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="HH:MM 24-hr format")
    days_of_week: Optional[List[int]] = Field(None, description="0=Monday, 6=Sunday. None = every day")
    is_active: bool = True


class ReminderUpdateRequest(CamelModel):
    title: Optional[str] = Field(None, min_length=2, max_length=180)
    scheduled_time: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    days_of_week: Optional[List[int]] = None
    is_active: Optional[bool] = None


class ReminderResponse(CamelModel):
    id: str
    reminder_type: str
    title: str
    scheduled_time: str
    days_of_week: Optional[List[int]] = None
    is_active: bool
    last_triggered_at: Optional[str] = None
    created_at: Optional[str] = None

    @classmethod
    def from_orm_model(cls, rem: Any) -> "ReminderResponse":
        return cls(
            id=rem.id,
            reminder_type=rem.reminder_type,
            title=rem.title,
            scheduled_time=rem.scheduled_time,
            days_of_week=rem.days_of_week,
            is_active=rem.is_active,
            last_triggered_at=rem.last_triggered_at.isoformat() if rem.last_triggered_at else None,
            created_at=rem.created_at.isoformat() if hasattr(rem, "created_at") and rem.created_at else None,
        )


class NotificationUpdateRequest(CamelModel):
    is_read: bool = True


class NotificationResponse(CamelModel):
    id: str
    title: str
    message: str
    category: str
    priority: str
    is_read: bool
    action_url: Optional[str] = None
    created_at: str

    @classmethod
    def from_orm_model(cls, notif: Any) -> "NotificationResponse":
        return cls(
            id=notif.id,
            title=notif.title,
            message=notif.message,
            category=notif.category,
            priority=notif.priority,
            is_read=notif.is_read,
            action_url=notif.action_url,
            created_at=notif.created_at.isoformat() if notif.created_at else datetime.utcnow().isoformat(),
        )

