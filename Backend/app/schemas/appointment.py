from datetime import datetime, timezone
from typing import List, Literal, Optional
from pydantic import AliasChoices, Field, computed_field, field_validator
from app.schemas.base import CamelModel

AppointmentType = Literal["in_person", "teleconsult", "home_visit"]
AppointmentStatus = Literal["upcoming", "completed", "cancelled"]


class AppointmentBase(CamelModel):
    doctor_name: str = Field(
        ...,
        min_length=2,
        max_length=128,
        description="Name of the physician or specialist",
        validation_alias=AliasChoices("doctor_name", "doctorName", "doctor"),
    )
    specialty: str = Field(
        default="General Medicine",
        max_length=128,
        description="Medical specialty or department",
    )
    clinic_hospital: str = Field(
        ...,
        min_length=2,
        max_length=180,
        description="Name and address of clinic, hospital or consult platform",
        validation_alias=AliasChoices("clinic_hospital", "clinicHospital", "location"),
    )
    date_time: datetime = Field(
        ...,
        description="Scheduled appointment date and time",
        validation_alias=AliasChoices("date_time", "dateTime", "datetime"),
    )
    appointment_type: AppointmentType = Field(
        default="in_person",
        description="Consultation format",
        validation_alias=AliasChoices("appointment_type", "appointmentType", "type"),
    )
    status: AppointmentStatus = Field(
        default="upcoming",
        description="Status of the appointment",
    )
    purpose: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Chief complaint, follow-up, or purpose of visit",
    )
    follow_up_reminder: bool = Field(
        default=True,
        description="Whether to generate an in-app reminder notification",
        validation_alias=AliasChoices("follow_up_reminder", "followUpReminder"),
    )
    notes: Optional[str] = Field(
        default=None,
        description="Doctor's notes, preparation instructions, or clinical remarks",
    )
    prescriptions_provided: Optional[List[str]] = Field(
        default=None,
        description="Prescriptions or medications prescribed during visit",
        validation_alias=AliasChoices("prescriptions_provided", "prescriptionsProvided", "prescriptions"),
    )

    @field_validator("date_time")
    @classmethod
    def ensure_timezone_aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v


class AppointmentCreateRequest(AppointmentBase):
    pass


class AppointmentUpdateRequest(CamelModel):
    doctor_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=128,
        validation_alias=AliasChoices("doctor_name", "doctorName", "doctor"),
    )
    specialty: Optional[str] = Field(default=None, max_length=128)
    clinic_hospital: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=180,
        validation_alias=AliasChoices("clinic_hospital", "clinicHospital", "location"),
    )
    date_time: Optional[datetime] = Field(
        default=None,
        validation_alias=AliasChoices("date_time", "dateTime", "datetime"),
    )
    appointment_type: Optional[AppointmentType] = Field(
        default=None,
        validation_alias=AliasChoices("appointment_type", "appointmentType", "type"),
    )
    status: Optional[AppointmentStatus] = None
    purpose: Optional[str] = Field(default=None, min_length=2, max_length=255)
    follow_up_reminder: Optional[bool] = Field(
        default=None,
        validation_alias=AliasChoices("follow_up_reminder", "followUpReminder"),
    )
    notes: Optional[str] = None
    prescriptions_provided: Optional[List[str]] = Field(
        default=None,
        validation_alias=AliasChoices("prescriptions_provided", "prescriptionsProvided", "prescriptions"),
    )

    @field_validator("date_time")
    @classmethod
    def ensure_timezone_aware(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None and v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v


class AppointmentResponse(CamelModel):
    id: str
    user_id: str
    doctor_name: str
    specialty: str
    clinic_hospital: str
    date_time: datetime
    appointment_type: AppointmentType
    status: AppointmentStatus
    purpose: str
    follow_up_reminder: bool
    notes: Optional[str] = None
    prescriptions_provided: Optional[List[str]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # Frontend interface aliases
    @computed_field
    @property
    def doctor(self) -> str:
        return self.doctor_name

    @computed_field
    @property
    def location(self) -> str:
        return self.clinic_hospital

    @computed_field
    @property
    def type(self) -> str:
        return self.appointment_type
