from datetime import datetime, timezone
from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class BodyRegion(Base):
    __tablename__ = "body_regions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    region_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    anatomical_side: Mapped[str] = mapped_column(String(24), default="midline", nullable=False)
    view_orientation: Mapped[str] = mapped_column(String(24), default="anterior", nullable=False)
    svg_path_id: Mapped[str] = mapped_column(String(64), nullable=True)
    pin_x: Mapped[float] = mapped_column(Float, nullable=True)
    pin_y: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("anatomical_side IN ('left', 'right', 'midline', 'bilateral')", name="chk_region_side"),
        CheckConstraint("view_orientation IN ('anterior', 'posterior', 'both')", name="chk_region_view"),
    )


class Symptom(Base, TimestampMixin):
    __tablename__ = "symptoms"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    region_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    region_name: Mapped[str] = mapped_column(String(128), nullable=False)
    anatomical_side: Mapped[str] = mapped_column(String(24), default="midline", nullable=False)
    symptom_name: Mapped[str] = mapped_column(String(160), nullable=False)
    pain_score: Mapped[int] = mapped_column(Integer, nullable=False)
    pain_type: Mapped[str] = mapped_column(String(32), default="dull-ache", nullable=False)
    onset_duration: Mapped[str] = mapped_column(String(64), nullable=False)
    frequency: Mapped[str] = mapped_column(String(32), default="on-movement", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="monitoring", nullable=False)
    aggravating_factors: Mapped[str] = mapped_column(Text, nullable=True)
    relieving_factors: Mapped[str] = mapped_column(Text, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="manual_entry", nullable=False)
    verified_by_patient: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("pain_score >= 0 AND pain_score <= 10", name="chk_symptom_pain_score"),
        CheckConstraint("pain_type IN ('throbbing', 'sharp', 'dull-ache', 'burning', 'stiffness', 'tingling')", name="chk_symptom_pain_type"),
        CheckConstraint("frequency IN ('constant', 'intermittent', 'on-movement', 'morning-only')", name="chk_symptom_frequency"),
        CheckConstraint("status IN ('monitoring', 'attention', 'resolved')", name="chk_symptom_status"),
        CheckConstraint("source IN ('aura_chat', 'manual_entry', 'check_in')", name="chk_symptom_source"),
    )

    user = relationship("User", back_populates="symptoms")
    history = relationship(
        "SymptomHistory",
        back_populates="symptom",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="SymptomHistory.created_at.desc()",
    )


class SymptomHistory(Base):
    __tablename__ = "symptom_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    symptom_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("symptoms.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    previous_status: Mapped[str] = mapped_column(String(24), nullable=True)
    new_status: Mapped[str] = mapped_column(String(24), nullable=False)
    pain_score: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    changed_by: Mapped[str] = mapped_column(String(128), default="patient", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    symptom = relationship("Symptom", back_populates="history")

