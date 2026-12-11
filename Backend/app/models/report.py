from datetime import datetime, timezone
from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class Report(Base, TimestampMixin):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="blood_test", nullable=False)
    report_date: Mapped[str] = mapped_column(String(10), nullable=False)
    lab_name: Mapped[str] = mapped_column(String(180), nullable=True)
    doctor_name: Mapped[str] = mapped_column(String(128), nullable=True)
    file_url: Mapped[str] = mapped_column(String(255), nullable=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[str] = mapped_column(String(32), nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), default="pdf", nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    summary_note: Mapped[str] = mapped_column(Text, nullable=True)
    ocr_raw_text: Mapped[str] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("category IN ('blood_test', 'imaging', 'prescription', 'discharge_summary', 'cardiac')", name="chk_report_category"),
        CheckConstraint("file_type IN ('pdf', 'image')", name="chk_report_file_type"),
        CheckConstraint("extraction_status IN ('processing', 'completed', 'manual_review_needed', 'failed')", name="chk_report_extraction_status"),
    )

    user = relationship("User", back_populates="reports")
    observations = relationship(
        "ReportObservation",
        back_populates="report",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="ReportObservation.created_at.asc()",
    )
    history = relationship(
        "ReportHistory",
        back_populates="report",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="ReportHistory.created_at.desc()",
    )


class ReportObservation(Base):
    __tablename__ = "report_observations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False)
    metric_value: Mapped[str] = mapped_column(String(64), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_range: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="normal", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_corrected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint("status IN ('normal', 'high', 'low', 'critical')", name="chk_observation_status"),
    )

    report = relationship("Report", back_populates="observations")


class ReportHistory(Base):
    __tablename__ = "report_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    report_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )

    report = relationship("Report", back_populates="history")

