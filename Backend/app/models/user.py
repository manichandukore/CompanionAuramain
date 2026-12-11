from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.base import TimestampMixin, generate_uuid


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="patient", nullable=False)

    # Relationships
    profile: Mapped["Profile"] = relationship(
        "Profile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="joined",
    )
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    check_ins = relationship("CheckIn", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    symptoms = relationship("Symptom", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    medications = relationship("Medication", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    reports = relationship("Report", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    appointments = relationship("Appointment", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    emergency_contacts = relationship("EmergencyContact", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    sos_events = relationship("SOSEvent", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    reminders = relationship("Reminder", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan", lazy="selectin")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan", lazy="selectin")


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(String(128), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(32), nullable=False)
    city: Mapped[str] = mapped_column(String(128), nullable=False)
    blood_group: Mapped[str] = mapped_column(String(16), nullable=True, default="B+")

    # Primary Caregiver Contact
    primary_caregiver_name: Mapped[str] = mapped_column(String(128), nullable=True)
    primary_caregiver_phone: Mapped[str] = mapped_column(String(32), nullable=True)
    primary_caregiver_relation: Mapped[str] = mapped_column(String(64), nullable=True)

    # Primary Consulting Doctor
    primary_doctor_name: Mapped[str] = mapped_column(String(128), nullable=True)
    primary_doctor_phone: Mapped[str] = mapped_column(String(32), nullable=True)
    primary_doctor_clinic: Mapped[str] = mapped_column(String(180), nullable=True)

    # Accessibility & Portal Preferences
    font_size: Mapped[str] = mapped_column(String(32), default="normal", nullable=False)
    high_contrast: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    voice_hints: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sms_notifications: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    whatsapp_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_summary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    caregiver_sync: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Aura Voice, Wake Word & Smart Medication Reminder Preferences
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    wake_word_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    wake_phrase: Mapped[str] = mapped_column(String(32), default="Hey Siri", nullable=False)
    auto_voice_response: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_submit_voice: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    voice_silence_timeout_ms: Mapped[int] = mapped_column(Integer, default=1800, nullable=False)
    snooze_interval_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    sound_notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    browser_notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        CheckConstraint("age >= 0 AND age <= 130", name="chk_profile_age_range"),
        CheckConstraint("font_size IN ('normal', 'large', 'extra-large')", name="chk_profile_font_size"),
    )

    user = relationship("User", back_populates="profile")
