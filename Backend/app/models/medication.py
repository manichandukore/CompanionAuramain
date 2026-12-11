from datetime import datetime, timezone
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class Medication(Base, TimestampMixin):
    __tablename__ = "medications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    dosage: Mapped[str] = mapped_column(String(64), nullable=False)
    form: Mapped[str] = mapped_column(String(24), default="tablet", nullable=False)
    frequency: Mapped[str] = mapped_column(String(24), default="once_daily", nullable=False)
    instructions: Mapped[str] = mapped_column(String(24), default="with_meal", nullable=False)
    purpose: Mapped[str] = mapped_column(String(180), nullable=False)
    prescribed_by: Mapped[str] = mapped_column(String(128), nullable=False)
    start_date: Mapped[str] = mapped_column(String(10), nullable=False)
    end_date: Mapped[str] = mapped_column(String(10), nullable=True)
    current_stock: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    refill_threshold: Mapped[int] = mapped_column(Integer, default=7, nullable=False)
    color_tag: Mapped[str] = mapped_column(String(32), default="#247C83", nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint("form IN ('tablet', 'capsule', 'syrup', 'injection', 'drops')", name="chk_med_form"),
        CheckConstraint("frequency IN ('once_daily', 'twice_daily', 'thrice_daily', 'as_needed', 'custom')", name="chk_med_frequency"),
        CheckConstraint("instructions IN ('before_meal', 'with_meal', 'after_meal', 'empty_stomach')", name="chk_med_instructions"),
        CheckConstraint("current_stock >= 0", name="chk_med_stock"),
        CheckConstraint("refill_threshold >= 0", name="chk_med_refill_threshold"),
    )

    user = relationship("User", back_populates="medications")
    schedules = relationship("Schedule", back_populates="medication", cascade="all, delete-orphan", lazy="selectin")
    doses = relationship("Dose", back_populates="medication", cascade="all, delete-orphan", lazy="selectin")


class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    medication_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("medications.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    scheduled_time: Mapped[str] = mapped_column(String(8), nullable=False)
    scheduled_slot: Mapped[str] = mapped_column(String(24), nullable=False)
    dosage_amount: Mapped[str] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("scheduled_slot IN ('morning', 'afternoon', 'evening', 'night')", name="chk_schedule_slot"),
    )

    medication = relationship("Medication", back_populates="schedules")
    doses = relationship("Dose", back_populates="schedule", lazy="selectin")


class Dose(Base):
    __tablename__ = "doses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    medication_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("medications.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    schedule_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("schedules.id", ondelete="SET NULL"),
        nullable=True,
    )
    dosage: Mapped[str] = mapped_column(String(64), nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(8), nullable=False)
    scheduled_slot: Mapped[str] = mapped_column(String(24), nullable=False)
    instructions: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    snoozed_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    snooze_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dose_date: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("status IN ('taken', 'missed', 'skipped', 'pending', 'snoozed')", name="chk_dose_status"),
        CheckConstraint("scheduled_slot IN ('morning', 'afternoon', 'evening', 'night')", name="chk_dose_slot"),
    )

    medication = relationship("Medication", back_populates="doses")
    schedule = relationship("Schedule", back_populates="doses")

