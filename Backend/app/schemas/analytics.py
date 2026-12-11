from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import Field
from app.schemas.base import CamelModel

PeriodType = Literal["7d", "30d", "90d"]


class DateRangeInfo(CamelModel):
    start_date: str
    end_date: str
    total_days: int


# --- Overview Analytics ---
class AdherenceTrendPoint(CamelModel):
    day: str
    date: str
    adherence: float
    scheduled: int
    taken: int


class SleepPainTrendPoint(CamelModel):
    day: str
    date: str
    sleep: float
    pain: float


class MoodDistributionItem(CamelModel):
    name: str  # "Great", "Good", "Neutral", "Low"
    value: int
    color: str


class AnalyticsOverviewResponse(CamelModel):
    period: PeriodType
    date_range: DateRangeInfo
    overall_adherence_percentage: float
    total_doses_scheduled: int
    total_doses_taken: int
    checkin_completion_rate: float
    total_checkins_logged: int
    expected_checkins: int
    average_sleep_hours: float
    mean_pain_score: float
    adherence_trend: List[AdherenceTrendPoint]
    sleep_and_pain_trend: List[SleepPainTrendPoint]
    mood_distribution: List[MoodDistributionItem]
    clinical_observations: List[str]


# --- Symptom Analytics ---
class PainProgressionPoint(CamelModel):
    date: str
    day: str
    average_pain: float
    max_pain: int
    symptom_count: int


class SymptomFrequencyItem(CamelModel):
    symptom: str
    region_id: Optional[str] = None
    count: int
    percentage: float
    average_pain: float


class PainTypeItem(CamelModel):
    pain_type: str
    count: int


class AnatomicalSideItem(CamelModel):
    side: str
    count: int


class SymptomAnalyticsResponse(CamelModel):
    period: PeriodType
    date_range: DateRangeInfo
    total_symptoms_logged: int
    active_symptoms_count: int
    resolved_symptoms_count: int
    average_pain_score: float
    pain_progression: List[PainProgressionPoint]
    symptom_frequency: List[SymptomFrequencyItem]
    pain_type_distribution: List[PainTypeItem]
    anatomical_side_distribution: List[AnatomicalSideItem]


# --- Medication Analytics ---
class DailyMedicationPoint(CamelModel):
    date: str
    day: str
    adherence: float
    scheduled: int
    taken: int
    missed: int
    skipped: int


class PerMedicationItem(CamelModel):
    medication_id: str
    name: str
    dosage: str
    scheduled_count: int
    taken_count: int
    adherence_percentage: float
    current_stock: int
    refill_threshold: int
    is_low_stock: bool


class SlotAdherenceItem(CamelModel):
    slot: str  # morning, afternoon, evening, night
    scheduled: int
    taken: int
    adherence_percentage: float


class MedicationAnalyticsResponse(CamelModel):
    period: PeriodType
    date_range: DateRangeInfo
    overall_adherence_percentage: float
    total_scheduled: int
    total_taken: int
    total_missed: int
    total_skipped: int
    daily_trend: List[DailyMedicationPoint]
    per_medication: List[PerMedicationItem]
    slot_breakdown: List[SlotAdherenceItem]
    refill_alerts: List[PerMedicationItem]


# --- Export Schemas ---
class PatientExportProfile(CamelModel):
    full_name: str
    age: int
    gender: str
    city: str
    blood_group: Optional[str] = None
    primary_caregiver_name: Optional[str] = None
    primary_caregiver_phone: Optional[str] = None


class DailyExportLog(CamelModel):
    date: str
    day: str
    checkin_logged: bool
    mood: Optional[str] = None
    sleep_hours: Optional[float] = None
    pain_score: Optional[int] = None
    vitals_bp: Optional[str] = None
    blood_sugar: Optional[int] = None
    doses_scheduled: int
    doses_taken: int
    daily_adherence_pct: float


class HealthExportResponse(CamelModel):
    report_title: str = "Senior Sathi - Comprehensive Clinical Health Summary"
    generated_at: datetime
    patient: PatientExportProfile
    period: PeriodType
    date_range: DateRangeInfo
    overview_metrics: Dict[str, Any]
    daily_logs: List[DailyExportLog]
    active_symptoms: List[Dict[str, Any]]
    active_medications: List[Dict[str, Any]]
    upcoming_appointments: List[Dict[str, Any]]
    clinical_observations: List[str]
    disclaimer: str = (
        "This summary is compiled from patient-logged wellness journals and medication tracking in Senior Sathi. "
        "It does not constitute automated medical diagnosis or algorithmic clinical risk stratification."
    )

