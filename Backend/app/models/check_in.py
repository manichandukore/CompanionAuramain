from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class CheckIn(Base, TimestampMixin):
    __tablename__ = "check_ins"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    checkin_date: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    time_of_day: Mapped[str] = mapped_column(String(16), nullable=False)
    mood: Mapped[str] = mapped_column(String(16), nullable=False)
    sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    sleep_quality: Mapped[str] = mapped_column(String(16), nullable=False)
    energy_level: Mapped[str] = mapped_column(String(16), nullable=False)
    pain_score: Mapped[int] = mapped_column(Integer, nullable=False)
    pain_location: Mapped[str] = mapped_column(String(128), nullable=True)

    # Optional Vitals
    systolic_bp: Mapped[int] = mapped_column(Integer, nullable=True)
    diastolic_bp: Mapped[int] = mapped_column(Integer, nullable=True)
    blood_sugar: Mapped[int] = mapped_column(Integer, nullable=True)
    blood_sugar_type: Mapped[str] = mapped_column(String(24), nullable=True)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=True)

    symptom_notes: Mapped[str] = mapped_column(Text, nullable=True)
    meds_taken_confirmed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    water_glasses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_draft: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "checkin_date", "time_of_day", name="uq_user_daily_checkin"),
        CheckConstraint("time_of_day IN ('morning', 'evening')", name="chk_checkin_time_of_day"),
        CheckConstraint("mood IN ('great', 'good', 'neutral', 'low')", name="chk_checkin_mood"),
        CheckConstraint("sleep_hours >= 0.0 AND sleep_hours <= 24.0", name="chk_checkin_sleep_hours"),
        CheckConstraint("sleep_quality IN ('sound', 'restless', 'interrupted', 'insomnia')", name="chk_checkin_sleep_quality"),
        CheckConstraint("energy_level IN ('high', 'normal', 'low', 'exhausted')", name="chk_checkin_energy_level"),
        CheckConstraint("pain_score >= 0 AND pain_score <= 10", name="chk_checkin_pain_score"),
        CheckConstraint("water_glasses >= 0", name="chk_checkin_water_glasses"),
    )

    user = relationship("User", back_populates="check_ins")

