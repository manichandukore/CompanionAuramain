from datetime import date as dt_date, datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import AliasChoices, Field
from app.schemas.base import CamelModel


class CheckInBase(CamelModel):
    date: Optional[str] = Field(
        None,
        description="ISO Date string YYYY-MM-DD. Defaults to today.",
        validation_alias=AliasChoices("date", "checkin_date", "checkinDate"),
    )
    time_of_day: Literal["morning", "evening"] = Field(
        default="morning",
        validation_alias=AliasChoices("time_of_day", "timeOfDay"),
    )
    mood: Literal["great", "good", "neutral", "low"]
    sleep_hours: float = Field(
        ...,
        ge=0.0,
        le=24.0,
        description="Hours of sleep (0-24)",
        validation_alias=AliasChoices("sleep_hours", "sleepHours"),
    )
    sleep_quality: Literal["sound", "restless", "interrupted", "insomnia"] = Field(
        default="sound",
        validation_alias=AliasChoices("sleep_quality", "sleepQuality"),
    )
    energy_level: Literal["high", "normal", "low", "exhausted"] = Field(
        default="normal",
        validation_alias=AliasChoices("energy_level", "energyLevel"),
    )
    pain_score: int = Field(
        ...,
        ge=0,
        le=10,
        description="Self-reported pain score (0-10)",
        validation_alias=AliasChoices("pain_score", "painScore"),
    )
    pain_location: Optional[str] = Field(
        None,
        validation_alias=AliasChoices("pain_location", "painLocation"),
    )
    systolic_bp: Optional[int] = Field(
        None,
        ge=40,
        le=260,
        validation_alias=AliasChoices("systolicBP", "systolicBp", "systolic_bp"),
    )
    diastolic_bp: Optional[int] = Field(
        None,
        ge=30,
        le=180,
        validation_alias=AliasChoices("diastolicBP", "diastolicBp", "diastolic_bp"),
    )
    blood_sugar: Optional[int] = Field(None, ge=20, le=600)
    blood_sugar_type: Optional[Literal["fasting", "post-prandial", "random"]] = None
    weight_kg: Optional[float] = Field(None, ge=20.0, le=300.0)
    symptom_notes: Optional[str] = None
    meds_taken_confirmed: bool = True
    water_glasses: int = Field(default=0, ge=0)
    is_draft: bool = False


class CheckInCreateRequest(CheckInBase):
    pass


class CheckInUpdateRequest(CamelModel):
    mood: Optional[Literal["great", "good", "neutral", "low"]] = None
    sleep_hours: Optional[float] = Field(None, ge=0.0, le=24.0)
    sleep_quality: Optional[Literal["sound", "restless", "interrupted", "insomnia"]] = None
    energy_level: Optional[Literal["high", "normal", "low", "exhausted"]] = None
    pain_score: Optional[int] = Field(None, ge=0, le=10)
    pain_location: Optional[str] = None
    systolic_bp: Optional[int] = Field(None, ge=40, le=260, alias="systolicBP")
    diastolic_bp: Optional[int] = Field(None, ge=30, le=180, alias="diastolicBP")
    blood_sugar: Optional[int] = Field(None, ge=20, le=600)
    blood_sugar_type: Optional[Literal["fasting", "post-prandial", "random"]] = None
    weight_kg: Optional[float] = Field(None, ge=20.0, le=300.0)
    symptom_notes: Optional[str] = None
    meds_taken_confirmed: Optional[bool] = None
    water_glasses: Optional[int] = Field(None, ge=0)
    is_draft: Optional[bool] = None


class CheckInResponse(CamelModel):
    id: str
    date: str
    timestamp: str
    time_of_day: str
    mood: str
    sleep_hours: float
    sleep_quality: str
    energy_level: str
    pain_score: int
    pain_location: Optional[str] = None
    systolic_bp: Optional[int] = Field(None, alias="systolicBP")
    diastolic_bp: Optional[int] = Field(None, alias="diastolicBP")
    blood_sugar: Optional[int] = None
    blood_sugar_type: Optional[str] = None
    weight_kg: Optional[float] = None
    symptom_notes: Optional[str] = None
    meds_taken_confirmed: bool
    water_glasses: int
    is_draft: bool

    @classmethod
    def from_orm_model(cls, chk: Any) -> "CheckInResponse":
        ts = chk.created_at.isoformat() if hasattr(chk, "created_at") and chk.created_at else f"{chk.checkin_date}T08:00:00.000Z"
        return cls(
            id=chk.id,
            date=chk.checkin_date,
            timestamp=ts,
            time_of_day=chk.time_of_day,
            mood=chk.mood,
            sleep_hours=chk.sleep_hours,
            sleep_quality=chk.sleep_quality,
            energy_level=chk.energy_level,
            pain_score=chk.pain_score,
            pain_location=chk.pain_location,
            systolic_bp=chk.systolic_bp,
            diastolic_bp=chk.diastolic_bp,
            blood_sugar=chk.blood_sugar,
            blood_sugar_type=chk.blood_sugar_type,
            weight_kg=chk.weight_kg,
            symptom_notes=chk.symptom_notes,
            meds_taken_confirmed=chk.meds_taken_confirmed,
            water_glasses=chk.water_glasses,
            is_draft=chk.is_draft,
        )


class TopSymptomItem(CamelModel):
    symptom: str
    count: int


class WellnessSummaryResponse(CamelModel):
    period: str
    adherence_percentage: int
    total_doses_scheduled: int
    total_doses_taken: int
    check_in_completion_rate: int
    average_sleep_hours: float
    average_pain_score: float
    top_reported_symptoms: List[TopSymptomItem]
    clinical_observations: List[str]
