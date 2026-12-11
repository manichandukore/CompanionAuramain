from datetime import date as dt_date, datetime
from typing import Any, List, Literal, Optional
from pydantic import Field, field_validator
from app.schemas.base import CamelModel

FoodInstruction = Literal["before_meal", "with_meal", "after_meal", "empty_stomach"]
MedicationForm = Literal["tablet", "capsule", "syrup", "injection", "drops"]
MedicationFrequency = Literal["once_daily", "twice_daily", "thrice_daily", "as_needed", "custom"]
DoseStatus = Literal["taken", "missed", "skipped", "pending", "snoozed"]
DoseSlot = Literal["morning", "afternoon", "evening", "night"]


class RefillEstimate(CamelModel):
    doses_per_day: int
    days_remaining: int
    run_out_date: Optional[str] = None
    refill_date: Optional[str] = None
    urgency: Literal["adequate", "refill_urgent", "out_of_stock"]
    is_low_stock: bool


class MedicationBase(CamelModel):
    name: str = Field(..., min_length=2, max_length=160, description="Name and strength of the medicine")
    dosage: str = Field(..., min_length=1, max_length=64, description="Prescribed dose (e.g. '40mg' or '1 tablet')")
    form: MedicationForm = "tablet"
    frequency: MedicationFrequency = "once_daily"
    instructions: FoodInstruction = "with_meal"
    purpose: str = Field(..., min_length=2, max_length=180, description="Condition treated (e.g. 'Blood pressure')")
    prescribed_by: str = Field(..., min_length=2, max_length=128, description="Doctor or clinic")
    start_date: str = Field(..., description="Start date YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="End date YYYY-MM-DD (optional)")
    scheduled_times: List[str] = Field(
        default=["09:00"],
        description="Daily scheduled times in HH:MM (24-hour) format",
    )
    current_stock: int = Field(default=30, ge=0, description="Remaining tablet count")
    refill_threshold: int = Field(default=7, ge=0, description="Minimum stock triggering refill reminder")
    color_tag: Optional[str] = Field(default="#247C83", max_length=32)
    notes: Optional[str] = None

    @field_validator("scheduled_times")
    @classmethod
    def validate_times(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("At least one scheduled time is required")
        for t in v:
            parts = t.split(":")
            if len(parts) != 2 or not (0 <= int(parts[0]) <= 23 and 0 <= int(parts[1]) <= 59):
                raise ValueError(f"Invalid time format: {t}. Expected HH:MM")
        return sorted(list(set(v)))


class MedicationCreateRequest(MedicationBase):
    pass


class MedicationUpdateRequest(CamelModel):
    name: Optional[str] = Field(None, min_length=2, max_length=160)
    dosage: Optional[str] = Field(None, min_length=1, max_length=64)
    form: Optional[MedicationForm] = None
    frequency: Optional[MedicationFrequency] = None
    instructions: Optional[FoodInstruction] = None
    purpose: Optional[str] = Field(None, min_length=2, max_length=180)
    prescribed_by: Optional[str] = Field(None, min_length=2, max_length=128)
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    scheduled_times: Optional[List[str]] = None
    current_stock: Optional[int] = Field(None, ge=0)
    refill_threshold: Optional[int] = Field(None, ge=0)
    color_tag: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class MedicationResponse(CamelModel):
    id: str
    name: str
    dosage: str
    form: str
    frequency: str
    instructions: str
    purpose: str
    prescribed_by: str
    start_date: str
    end_date: Optional[str] = None
    scheduled_times: List[str]
    current_stock: int
    refill_threshold: int
    color_tag: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool
    refill_estimate: Optional[RefillEstimate] = None
    adherence_percentage: Optional[float] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_orm_model(
        cls,
        med: Any,
        scheduled_times: Optional[List[str]] = None,
        refill_est: Optional[RefillEstimate] = None,
        adherence: Optional[float] = None,
    ) -> "MedicationResponse":
        times = scheduled_times or [s.scheduled_time for s in med.schedules if s.is_active]
        return cls(
            id=med.id,
            name=med.name,
            dosage=med.dosage,
            form=med.form,
            frequency=med.frequency,
            instructions=med.instructions,
            purpose=med.purpose,
            prescribed_by=med.prescribed_by,
            start_date=med.start_date,
            end_date=med.end_date,
            scheduled_times=times,
            current_stock=med.current_stock,
            refill_threshold=med.refill_threshold,
            color_tag=med.color_tag,
            notes=med.notes,
            is_active=med.is_active,
            refill_estimate=refill_est,
            adherence_percentage=adherence,
            created_at=med.created_at.isoformat() if hasattr(med, "created_at") and med.created_at else None,
            updated_at=med.updated_at.isoformat() if hasattr(med, "updated_at") and med.updated_at else None,
        )


class DoseUpdateRequest(CamelModel):
    status: DoseStatus
    taken_at: Optional[str] = None


class DoseSnoozeRequest(CamelModel):
    minutes: Optional[int] = Field(None, ge=1, le=180, description="Snooze duration in minutes")


class DoseResponse(CamelModel):
    id: str
    medication_id: str
    medication_name: str
    dosage: str
    scheduled_time: str
    scheduled_slot: DoseSlot
    instructions: FoodInstruction
    status: DoseStatus
    taken_at: Optional[str] = None
    snoozed_until: Optional[str] = None
    snooze_count: int = 0
    date: str

    @classmethod
    def from_orm_model(cls, dose: Any) -> "DoseResponse":
        med_name = dose.medication.name if dose.medication else "Medication"
        return cls(
            id=dose.id,
            medication_id=dose.medication_id,
            medication_name=med_name,
            dosage=dose.dosage,
            scheduled_time=dose.scheduled_time,
            scheduled_slot=dose.scheduled_slot,
            instructions=dose.instructions,
            status=dose.status,
            taken_at=dose.taken_at.isoformat() if dose.taken_at else None,
            snoozed_until=dose.snoozed_until.isoformat() if getattr(dose, "snoozed_until", None) else None,
            snooze_count=int(getattr(dose, "snooze_count", 0) or 0),
            date=dose.dose_date,
        )


class DueMedicationReminderResponse(CamelModel):
    dose_id: str
    medication_id: str
    medication_name: str
    dosage: str
    scheduled_time: str
    scheduled_slot: DoseSlot
    instructions: str
    status: DoseStatus
    dose_date: str
    snoozed_until: Optional[str] = None
    snooze_count: int = 0
    is_overdue: bool = False
    minutes_overdue: int = 0
    default_snooze_minutes: int = 10


class AdherenceSummaryResponse(CamelModel):
    total_scheduled: int
    taken_count: int
    missed_count: int
    skipped_count: int
    pending_count: int
    adherence_rate: float
    formula: str
    period_start: str
    period_end: str

