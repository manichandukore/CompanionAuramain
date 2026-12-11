from datetime import datetime, timezone
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class Reminder(Base, TimestampMixin):
    __tablename__ = "reminders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    reminder_type: Mapped[str] = mapped_column(String(32), default="custom", nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(8), nullable=False)
    days_of_week: Mapped[list] = mapped_column(JSON, nullable=True)
    medication_id: Mapped[str] = mapped_column(String(36), ForeignKey("medications.id", ondelete="CASCADE"), index=True, nullable=True)
    schedule_id: Mapped[str] = mapped_column(String(36), ForeignKey("schedules.id", ondelete="CASCADE"), index=True, nullable=True)
    dosage: Mapped[str] = mapped_column(String(64), nullable=True)
    instructions: Mapped[str] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("reminder_type IN ('medication', 'check_in', 'appointment', 'water', 'custom')", name="chk_reminder_type"),
    )

    user = relationship("User", back_populates="reminders")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="system", nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default="normal", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    action_url: Mapped[str] = mapped_column(String(255), nullable=True)
    source_key: Mapped[str] = mapped_column(String(128), index=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("category IN ('alert', 'reminder', 'system', 'sos')", name="chk_notification_category"),
        CheckConstraint("priority IN ('low', 'normal', 'high', 'urgent')", name="chk_notification_priority"),
    )

    user = relationship("User", back_populates="notifications")

