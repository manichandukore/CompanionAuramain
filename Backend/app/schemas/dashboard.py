from datetime import datetime
from typing import List, Optional
from pydantic import AliasChoices, Field, computed_field
from app.schemas.base import CamelModel


class TodayCheckInSummary(CamelModel):
    completed: bool = False
    checkin_id: Optional[str] = None
    time_of_day: Optional[str] = None
    mood: Optional[str] = None
    sleep_hours: Optional[float] = None
    pain_score: Optional[int] = None
    meds_confirmed: Optional[bool] = None


class TodayDosesSummary(CamelModel):
    total: int = 0
    taken: int = 0
    pending: int = 0
    missed: int = 0
    skipped: int = 0
    completion_percentage: float = 0.0
    next_pending_dose: Optional[dict] = None


class UpcomingAppointmentSummary(CamelModel):
    id: str
    doctor_name: str
    specialty: str
    clinic_hospital: str
    date_time: datetime
    appointment_type: str
    purpose: str


class WeeklyTrendPoint(CamelModel):
    day: str  # "Mon", "Tue", etc.
    date: str  # "YYYY-MM-DD"
    adherence: float = 0.0  # 0.0 - 100.0
    pain: float = 0.0  # 0.0 - 10.0
    sleep: float = 0.0  # hours


class RecentVitalsSummary(CamelModel):
    systolic_bp: Optional[int] = Field(None, validation_alias=AliasChoices("systolicBP", "systolicBp", "systolic_bp"))
    diastolic_bp: Optional[int] = Field(None, validation_alias=AliasChoices("diastolicBP", "diastolicBp", "diastolic_bp"))
    blood_sugar: Optional[int] = None
    blood_sugar_type: Optional[str] = None
    weight_kg: Optional[float] = None
    recorded_date: Optional[str] = None

    @computed_field
    @property
    def systolicBP(self) -> Optional[int]:
        return self.systolic_bp

    @computed_field
    @property
    def diastolicBP(self) -> Optional[int]:
        return self.diastolic_bp


class DashboardSummaryResponse(CamelModel):
    today_date: str
    today_check_in: TodayCheckInSummary
    today_doses: TodayDosesSummary
    active_symptoms_count: int = 0
    upcoming_appointments: List[UpcomingAppointmentSummary] = []
    nearest_appointment: Optional[UpcomingAppointmentSummary] = None
    adherence_rate_7d: float = Field(default=0.0, serialization_alias="adherenceRate7d")
    checkin_completion_rate_7d: float = Field(default=0.0, serialization_alias="checkinCompletionRate7d")
    weekly_trend: List[WeeklyTrendPoint] = []
    recent_vitals: Optional[RecentVitalsSummary] = None
    active_sos_alert: bool = False

