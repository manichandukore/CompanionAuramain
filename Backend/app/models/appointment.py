from datetime import datetime
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class Appointment(Base, TimestampMixin):
    __tablename__ = "appointments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    doctor_name: Mapped[str] = mapped_column(String(128), nullable=False)
    specialty: Mapped[str] = mapped_column(String(128), nullable=False)
    clinic_hospital: Mapped[str] = mapped_column(String(180), nullable=False)
    date_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    appointment_type: Mapped[str] = mapped_column(String(24), default="in_person", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="upcoming", nullable=False)
    purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    follow_up_reminder: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    prescriptions_provided: Mapped[list] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        CheckConstraint("appointment_type IN ('in_person', 'teleconsult', 'home_visit')", name="chk_appointment_type"),
        CheckConstraint("status IN ('upcoming', 'completed', 'cancelled')", name="chk_appointment_status"),
    )

    user = relationship("User", back_populates="appointments")

    @property
    def doctor(self) -> str:
        return self.doctor_name

    @property
    def location(self) -> str:
        return self.clinic_hospital

    @property
    def type(self) -> str:
        return self.appointment_type

