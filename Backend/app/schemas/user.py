from typing import Any, Optional
from pydantic import EmailStr, Field
from app.schemas.base import CamelModel


class PreferencesSchema(CamelModel):
    font_size: str = Field(default="normal", description="normal | large | extra-large")
    high_contrast: bool = Field(default=False)
    voice_hints: bool = Field(default=True)
    sms_notifications: bool = Field(default=True)
    whatsapp_alerts: bool = Field(default=True)
    email_summary: bool = Field(default=True)
    caregiver_sync: bool = Field(default=True)
    timezone: str = Field(default="Asia/Kolkata")
    wake_word_enabled: bool = Field(default=False)
    wake_phrase: str = Field(default="Hey Siri")
    auto_voice_response: bool = Field(default=True)
    auto_submit_voice: bool = Field(default=True)
    voice_silence_timeout_ms: int = Field(default=1800, ge=800, le=5000)
    snooze_interval_minutes: int = Field(default=10, ge=1, le=120)
    sound_notifications_enabled: bool = Field(default=True)
    browser_notifications_enabled: bool = Field(default=False)

    @classmethod
    def from_profile(cls, prof: Any) -> "PreferencesSchema":
        if not prof:
            return cls()
        return cls(
            font_size=prof.font_size,
            high_contrast=prof.high_contrast,
            voice_hints=prof.voice_hints,
            sms_notifications=prof.sms_notifications,
            whatsapp_alerts=prof.whatsapp_alerts,
            email_summary=prof.email_summary,
            caregiver_sync=prof.caregiver_sync,
            timezone=getattr(prof, "timezone", None) or "Asia/Kolkata",
            wake_word_enabled=bool(getattr(prof, "wake_word_enabled", False)),
            wake_phrase=getattr(prof, "wake_phrase", None) or "Hey Siri",
            auto_voice_response=bool(getattr(prof, "auto_voice_response", True)),
            auto_submit_voice=bool(getattr(prof, "auto_submit_voice", True)),
            voice_silence_timeout_ms=int(getattr(prof, "voice_silence_timeout_ms", None) or 1800),
            snooze_interval_minutes=int(getattr(prof, "snooze_interval_minutes", None) or 10),
            sound_notifications_enabled=bool(getattr(prof, "sound_notifications_enabled", True)),
            browser_notifications_enabled=bool(getattr(prof, "browser_notifications_enabled", False)),
        )


class PreferencesUpdateRequest(CamelModel):
    font_size: Optional[str] = Field(None, description="normal | large | extra-large")
    high_contrast: Optional[bool] = None
    voice_hints: Optional[bool] = None
    sms_notifications: Optional[bool] = None
    whatsapp_alerts: Optional[bool] = None
    email_summary: Optional[bool] = None
    caregiver_sync: Optional[bool] = None
    timezone: Optional[str] = Field(None, max_length=64)
    wake_word_enabled: Optional[bool] = None
    wake_phrase: Optional[str] = Field(None, max_length=32)
    auto_voice_response: Optional[bool] = None
    auto_submit_voice: Optional[bool] = None
    voice_silence_timeout_ms: Optional[int] = Field(None, ge=800, le=5000)
    snooze_interval_minutes: Optional[int] = Field(None, ge=1, le=120)
    sound_notifications_enabled: Optional[bool] = None
    browser_notifications_enabled: Optional[bool] = None


class CaregiverSummary(CamelModel):
    name: str
    relationship: str
    phone: str
    status: str = "active"


class DoctorSummary(CamelModel):
    name: str
    specialty: str
    clinic: str
    phone: str


class UserResponse(CamelModel):
    id: str
    name: str
    email: str
    phone: str
    age: int
    gender: str
    city: str
    blood_group: Optional[str] = "B+"
    primary_caregiver: Optional[CaregiverSummary] = None
    primary_doctor: Optional[DoctorSummary] = None
    preferences: PreferencesSchema


class RegisterRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=128)
    email: EmailStr
    phone: str = Field(..., min_length=8, max_length=32)
    age: int = Field(..., ge=45, le=120, description="Senior wellness verification")
    gender: str = Field(..., min_length=2, max_length=32)
    city: str = Field(..., min_length=2, max_length=128)
    password: str = Field(..., min_length=8, description="Minimum 8 characters")
    caregiver_name: Optional[str] = None
    caregiver_phone: Optional[str] = None


class LoginRequest(CamelModel):
    identifier: str = Field(..., description="Registered email address or mobile phone")
    password: str = Field(..., min_length=1)
    remember_me: Optional[bool] = True


class TokenResponse(CamelModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
    # For 1:1 frontend compatibility with existing authService
    token: str


class RefreshTokenRequest(CamelModel):
    refresh_token: Optional[str] = Field(None, description="Optional if provided via HttpOnly cookie")


class RefreshResponse(CamelModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ForgotPasswordRequest(CamelModel):
    identifier: str = Field(..., description="Registered email address or mobile phone")


class ForgotPasswordResponse(CamelModel):
    success: bool
    message: str
    debug_reset_token: Optional[str] = None


class ResetPasswordRequest(CamelModel):
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8)


class ProfileUpdateRequest(CamelModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    phone: Optional[str] = Field(None, min_length=8, max_length=32)
    age: Optional[int] = Field(None, ge=45, le=120)
    gender: Optional[str] = None
    city: Optional[str] = None
    blood_group: Optional[str] = None
    caregiver_name: Optional[str] = None
    caregiver_phone: Optional[str] = None
    doctor_name: Optional[str] = None
    doctor_phone: Optional[str] = None
    doctor_clinic: Optional[str] = None


class MessageResponse(CamelModel):
    success: bool
    message: str
