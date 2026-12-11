from collections import defaultdict
import csv
from datetime import date as dt_date, datetime, timedelta, timezone
import io
import logging
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.appointment import Appointment
from app.models.check_in import CheckIn
from app.models.emergency import SOSEvent
from app.models.medication import Dose, Medication
from app.models.symptom import Symptom, SymptomHistory
from app.models.user import User
from app.repositories.user_repository import user_repository
from app.schemas.analytics import (
    AdherenceTrendPoint,
    AnatomicalSideItem,
    AnalyticsOverviewResponse,
    DailyExportLog,
    DailyMedicationPoint,
    DateRangeInfo,
    HealthExportResponse,
    MedicationAnalyticsResponse,
    MoodDistributionItem,
    PainProgressionPoint,
    PainTypeItem,
    PatientExportProfile,
    PerMedicationItem,
    PeriodType,
    SleepPainTrendPoint,
    SlotAdherenceItem,
    SymptomAnalyticsResponse,
    SymptomFrequencyItem,
)
from app.schemas.dashboard import (
    DashboardSummaryResponse,
    RecentVitalsSummary,
    TodayCheckInSummary,
    TodayDosesSummary,
    UpcomingAppointmentSummary,
    WeeklyTrendPoint,
)

logger = logging.getLogger("senior_sathi.analytics")


class AnalyticsService:
    """
    High-performance, reusable health analytics & aggregated dashboard service.
    
    Clinical & Safety Guardrails:
    1. Zero fabrication of clinical risk scores or ML predictive models.
    2. Strict mathematical aggregation from patient's PostgreSQL/SQLite records.
    3. Proper timezone boundary alignment using configured TIMEZONE (Asia/Kolkata).
    4. Resilient handling of empty datasets, missing vitals, and division-by-zero.
    """

    def __init__(self):
        try:
            self._tz = ZoneInfo(settings.TIMEZONE)
        except Exception:
            self._tz = ZoneInfo("UTC")

    def _get_date_window(self, period: str) -> Tuple[dt_date, dt_date, int, List[dt_date]]:
        """Return start_date, end_date, total_days, and day list in local timezone."""
        total_days = 7
        if period == "30d":
            total_days = 30
        elif period == "90d":
            total_days = 90

        today_local = datetime.now(self._tz).date()
        start_local = today_local - timedelta(days=total_days - 1)
        date_list = [start_local + timedelta(days=i) for i in range(total_days)]
        return start_local, today_local, total_days, date_list

    # =========================================================================
    # 1. DASHBOARD SUMMARY API
    # =========================================================================

    def get_dashboard_summary(self, db: Session, user_id: str) -> DashboardSummaryResponse:
        """
        Aggregate key dashboard metrics for senior home view:
        - Today's check-in status
        - Today's medication doses & next pending dose
        - Active symptoms count
        - Upcoming appointments
        - 7-day adherence & check-in completion rates
        - 7-day trend chart points (Recharts AreaChart ready)
        - Recent vitals from latest recorded check-in
        - Active SOS alert flag
        """
        today_local = datetime.now(self._tz).date()
        today_str = today_local.isoformat()

        # 1. Today's Check-In
        today_checkins = (
            db.query(CheckIn)
            .filter(CheckIn.user_id == user_id, CheckIn.checkin_date == today_str)
            .order_by(CheckIn.created_at.desc())
            .all()
        )
        if today_checkins:
            latest_chk = today_checkins[0]
            today_checkin_summary = TodayCheckInSummary(
                completed=True,
                checkin_id=latest_chk.id,
                time_of_day=latest_chk.time_of_day,
                mood=latest_chk.mood,
                sleep_hours=latest_chk.sleep_hours,
                pain_score=latest_chk.pain_score,
                meds_confirmed=latest_chk.meds_taken_confirmed,
            )
        else:
            today_checkin_summary = TodayCheckInSummary(completed=False)

        # 2. Today's Medication Doses
        today_doses = (
            db.query(Dose)
            .options(joinedload(Dose.medication))
            .filter(Dose.user_id == user_id, Dose.dose_date == today_str)
            .order_by(Dose.scheduled_time.asc())
            .all()
        )
        total_today = len(today_doses)
        taken_today = sum(1 for d in today_doses if d.status == "taken")
        pending_today = sum(1 for d in today_doses if d.status == "pending")
        missed_today = sum(1 for d in today_doses if d.status == "missed")
        skipped_today = sum(1 for d in today_doses if d.status == "skipped")

        completion_pct = round((taken_today / total_today * 100.0), 1) if total_today > 0 else 0.0

        next_pending = None
        for d in today_doses:
            if d.status == "pending":
                next_pending = {
                    "id": d.id,
                    "medicationId": d.medication_id,
                    "medicationName": d.medication.name if d.medication else "Medication",
                    "dosage": d.dosage,
                    "scheduledTime": d.scheduled_time,
                    "scheduledSlot": d.scheduled_slot,
                    "instructions": d.instructions,
                }
                break

        today_doses_summary = TodayDosesSummary(
            total=total_today,
            taken=taken_today,
            pending=pending_today,
            missed=missed_today,
            skipped=skipped_today,
            completion_percentage=completion_pct,
            next_pending_dose=next_pending,
        )

        # 3. Active Symptoms Count
        active_symptoms_count = (
            db.query(Symptom)
            .filter(Symptom.user_id == user_id, Symptom.status != "resolved")
            .count()
        )

        # 4. Upcoming Appointments
        now_utc = datetime.now(timezone.utc)
        upcoming_apts = (
            db.query(Appointment)
            .filter(
                Appointment.user_id == user_id,
                Appointment.status == "upcoming",
                Appointment.date_time >= now_utc - timedelta(hours=2),
            )
            .order_by(Appointment.date_time.asc())
            .limit(5)
            .all()
        )
        upcoming_list = [
            UpcomingAppointmentSummary(
                id=a.id,
                doctor_name=a.doctor_name,
                specialty=a.specialty,
                clinic_hospital=a.clinic_hospital,
                date_time=a.date_time,
                appointment_type=a.appointment_type,
                purpose=a.purpose,
            )
            for a in upcoming_apts
        ]
        nearest_apt = upcoming_list[0] if upcoming_list else None

        # 5. 7-Day Weekly Trend & Adherence Calculation
        start_7d, _, days_7, date_list_7d = self._get_date_window("7d")
        doses_7d = (
            db.query(Dose)
            .filter(
                Dose.user_id == user_id,
                Dose.dose_date >= start_7d.isoformat(),
                Dose.dose_date <= today_str,
            )
            .all()
        )
        checkins_7d = (
            db.query(CheckIn)
            .filter(
                CheckIn.user_id == user_id,
                CheckIn.checkin_date >= start_7d.isoformat(),
                CheckIn.checkin_date <= today_str,
            )
            .all()
        )

        # Group by date
        doses_by_date = defaultdict(list)
        for d in doses_7d:
            doses_by_date[d.dose_date].append(d)

        checkins_by_date = defaultdict(list)
        for c in checkins_7d:
            checkins_by_date[c.checkin_date].append(c)

        weekly_trend: List[WeeklyTrendPoint] = []
        for d_date in date_list_7d:
            d_str = d_date.isoformat()
            day_name = d_date.strftime("%a")

            # Daily adherence
            day_doses = doses_by_date.get(d_str, [])
            day_sched = len(day_doses)
            day_taken = sum(1 for d in day_doses if d.status == "taken")
            day_adh = round((day_taken / day_sched * 100.0), 1) if day_sched > 0 else 100.0

            # Daily pain and sleep
            day_chks = checkins_by_date.get(d_str, [])
            day_pain = round(sum(c.pain_score for c in day_chks) / len(day_chks), 1) if day_chks else 0.0
            day_sleep = round(sum(c.sleep_hours for c in day_chks) / len(day_chks), 1) if day_chks else 0.0

            weekly_trend.append(
                WeeklyTrendPoint(
                    day=day_name,
                    date=d_str,
                    adherence=day_adh,
                    pain=day_pain,
                    sleep=day_sleep,
                )
            )

        total_sched_7d = len(doses_7d)
        total_taken_7d = sum(1 for d in doses_7d if d.status == "taken")
        adherence_rate_7d = (
            round((total_taken_7d / total_sched_7d * 100.0), 1) if total_sched_7d > 0 else 100.0
        )
        unique_checkin_days_7d = len(checkins_by_date)
        checkin_completion_7d = round((unique_checkin_days_7d / 7.0 * 100.0), 1)

        # 6. Recent Vitals (latest check-in with BP or sugar)
        recent_vitals_chk = (
            db.query(CheckIn)
            .filter(
                CheckIn.user_id == user_id,
                (CheckIn.systolic_bp.isnot(None) | CheckIn.blood_sugar.isnot(None)),
            )
            .order_by(CheckIn.checkin_date.desc(), CheckIn.created_at.desc())
            .first()
        )
        recent_vitals = None
        if recent_vitals_chk:
            recent_vitals = RecentVitalsSummary(
                systolic_bp=recent_vitals_chk.systolic_bp,
                diastolic_bp=recent_vitals_chk.diastolic_bp,
                blood_sugar=recent_vitals_chk.blood_sugar,
                blood_sugar_type=recent_vitals_chk.blood_sugar_type,
                weight_kg=recent_vitals_chk.weight_kg,
                recorded_date=recent_vitals_chk.checkin_date,
            )

        # 7. Active SOS alert flag
        active_sos = (
            db.query(SOSEvent)
            .filter(SOSEvent.user_id == user_id, SOSEvent.status == "active")
            .count()
            > 0
        )

        return DashboardSummaryResponse(
            today_date=today_str,
            today_check_in=today_checkin_summary,
            today_doses=today_doses_summary,
            active_symptoms_count=active_symptoms_count,
            upcoming_appointments=upcoming_list,
            nearest_appointment=nearest_apt,
            adherence_rate_7d=adherence_rate_7d,
            checkin_completion_rate_7d=checkin_completion_7d,
            weekly_trend=weekly_trend,
            recent_vitals=recent_vitals,
            active_sos_alert=active_sos,
        )

    # =========================================================================
    # 2. ANALYTICS OVERVIEW API
    # =========================================================================

    def get_overview(
        self, db: Session, user_id: str, period: PeriodType = "7d"
    ) -> AnalyticsOverviewResponse:
        """
        Compute holistic overview analytics matching React Recharts components:
        - Summary metrics (adherence %, check-in consistency, avg sleep, mean pain)
        - Adherence trend bar chart series
        - Sleep & pain dual line chart series
        - Emotional well-being mood distribution pie chart
        - Factual clinical observations
        """
        start_date, end_date, total_days, date_list = self._get_date_window(period)
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        # Query check-ins & doses in window
        checkins = (
            db.query(CheckIn)
            .filter(
                CheckIn.user_id == user_id,
                CheckIn.checkin_date >= start_str,
                CheckIn.checkin_date <= end_str,
            )
            .order_by(CheckIn.checkin_date.asc())
            .all()
        )

        doses = (
            db.query(Dose)
            .filter(
                Dose.user_id == user_id,
                Dose.dose_date >= start_str,
                Dose.dose_date <= end_str,
            )
            .order_by(Dose.dose_date.asc())
            .all()
        )

        # Group data by date
        doses_by_date = defaultdict(list)
        for d in doses:
            doses_by_date[d.dose_date].append(d)

        checkins_by_date = defaultdict(list)
        for c in checkins:
            checkins_by_date[c.checkin_date].append(c)

        # Adherence & Sleep/Pain Trends
        adherence_trend: List[AdherenceTrendPoint] = []
        sleep_pain_trend: List[SleepPainTrendPoint] = []
        mood_counts = {"great": 0, "good": 0, "neutral": 0, "low": 0}

        for cur_dt in date_list:
            d_str = cur_dt.isoformat()
            day_name = cur_dt.strftime("%a")

            # Doses on this day
            d_list = doses_by_date.get(d_str, [])
            sched = len(d_list)
            taken = sum(1 for d in d_list if d.status == "taken")
            adh_pct = round((taken / sched * 100.0), 1) if sched > 0 else 100.0

            adherence_trend.append(
                AdherenceTrendPoint(
                    day=day_name,
                    date=d_str,
                    adherence=adh_pct,
                    scheduled=sched,
                    taken=taken,
                )
            )

            # Check-ins on this day
            c_list = checkins_by_date.get(d_str, [])
            if c_list:
                sleep_val = round(sum(c.sleep_hours for c in c_list) / len(c_list), 1)
                pain_val = round(sum(c.pain_score for c in c_list) / len(c_list), 1)
                for c in c_list:
                    m = (c.mood or "neutral").lower()
                    if m in mood_counts:
                        mood_counts[m] += 1
            else:
                sleep_val = 0.0
                pain_val = 0.0

            sleep_pain_trend.append(
                SleepPainTrendPoint(
                    day=day_name,
                    date=d_str,
                    sleep=sleep_val,
                    pain=pain_val,
                )
            )

        # Overall Aggregates
        total_sched = len(doses)
        total_taken = sum(1 for d in doses if d.status == "taken")
        overall_adh = round((total_taken / total_sched * 100.0), 1) if total_sched > 0 else 100.0

        total_chks_logged = len(checkins_by_date)
        checkin_rate = round((total_chks_logged / float(total_days) * 100.0), 1)

        avg_sleep = (
            round(sum(c.sleep_hours for c in checkins) / len(checkins), 1) if checkins else 0.0
        )
        mean_pain = (
            round(sum(c.pain_score for c in checkins) / len(checkins), 1) if checkins else 0.0
        )

        # Mood Distribution Pie Chart Data (Colors aligned with React component)
        mood_distribution = [
            MoodDistributionItem(name="Great", value=mood_counts["great"], color="#3B8664"),
            MoodDistributionItem(name="Good", value=mood_counts["good"], color="#285F9C"),
            MoodDistributionItem(name="Neutral", value=mood_counts["neutral"], color="#B87A28"),
            MoodDistributionItem(name="Low", value=mood_counts["low"], color="#A83B3B"),
        ]

        # Clinical Observations derived strictly from facts
        observations = self._generate_clinical_observations(
            period=period,
            adherence=overall_adh,
            total_sched=total_sched,
            checkin_rate=checkin_rate,
            avg_sleep=avg_sleep,
            mean_pain=mean_pain,
            has_checkins=len(checkins) > 0,
        )

        return AnalyticsOverviewResponse(
            period=period,
            date_range=DateRangeInfo(
                start_date=start_str,
                end_date=end_str,
                total_days=total_days,
            ),
            overall_adherence_percentage=overall_adh,
            total_doses_scheduled=total_sched,
            total_doses_taken=total_taken,
            checkin_completion_rate=checkin_rate,
            total_checkins_logged=total_chks_logged,
            expected_checkins=total_days,
            average_sleep_hours=avg_sleep,
            mean_pain_score=mean_pain,
            adherence_trend=adherence_trend,
            sleep_and_pain_trend=sleep_pain_trend,
            mood_distribution=mood_distribution,
            clinical_observations=observations,
        )

    # =========================================================================
    # 3. SYMPTOM ANALYTICS API
    # =========================================================================

    def get_symptom_analytics(
        self, db: Session, user_id: str, period: PeriodType = "7d"
    ) -> SymptomAnalyticsResponse:
        """
        Aggregate symptom progression, anatomical distributions, and frequency:
        - Daily pain progression (average & peak severity)
        - Top reported symptoms by frequency and average pain score
        - Pain characterization distribution (throbbing, dull, sharp, stiffness)
        - Anatomical side distribution (left, right, bilateral, center)
        """
        start_date, end_date, total_days, date_list = self._get_date_window(period)
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        # All symptoms for this user
        symptoms = db.query(Symptom).filter(Symptom.user_id == user_id).all()
        total_symptoms = len(symptoms)
        active_symptoms = sum(1 for s in symptoms if s.status != "resolved")
        resolved_symptoms = sum(1 for s in symptoms if s.status == "resolved")

        # Check-in pain records in window for progression tracking
        checkins = (
            db.query(CheckIn)
            .filter(
                CheckIn.user_id == user_id,
                CheckIn.checkin_date >= start_str,
                CheckIn.checkin_date <= end_str,
            )
            .all()
        )
        checkins_by_date = defaultdict(list)
        for c in checkins:
            checkins_by_date[c.checkin_date].append(c)

        # 1. Pain Progression time-series
        pain_progression: List[PainProgressionPoint] = []
        for cur_dt in date_list:
            d_str = cur_dt.isoformat()
            day_name = cur_dt.strftime("%a")
            day_chks = checkins_by_date.get(d_str, [])
            if day_chks:
                avg_p = round(sum(c.pain_score for c in day_chks) / len(day_chks), 1)
                max_p = max(c.pain_score for c in day_chks)
                count_p = len(day_chks)
            else:
                avg_p = 0.0
                max_p = 0
                count_p = 0

            pain_progression.append(
                PainProgressionPoint(
                    date=d_str,
                    day=day_name,
                    average_pain=avg_p,
                    max_pain=max_p,
                    symptom_count=count_p,
                )
            )

        # 2. Symptom Frequency & Pain per Symptom
        symptom_groups: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "pain_total": 0, "region_id": None}
        )
        pain_type_counts = defaultdict(int)
        side_counts = defaultdict(int)

        for s in symptoms:
            name = s.symptom_name or s.region_name
            symptom_groups[name]["count"] += 1
            symptom_groups[name]["pain_total"] += s.pain_score
            symptom_groups[name]["region_id"] = s.region_id

            if s.pain_type:
                pain_type_counts[s.pain_type.lower()] += 1
            if s.anatomical_side:
                side_counts[s.anatomical_side.lower()] += 1

        frequency_list: List[SymptomFrequencyItem] = []
        for name, data in symptom_groups.items():
            cnt = data["count"]
            avg_p = round(data["pain_total"] / cnt, 1) if cnt > 0 else 0.0
            pct = round(cnt / float(max(1, total_symptoms)) * 100.0, 1)
            frequency_list.append(
                SymptomFrequencyItem(
                    symptom=name,
                    region_id=data["region_id"],
                    count=cnt,
                    percentage=pct,
                    average_pain=avg_p,
                )
            )
        frequency_list.sort(key=lambda x: x.count, reverse=True)

        # 3. Pain Type & Anatomical Side Distributions
        pain_types = [
            PainTypeItem(pain_type=pt.capitalize(), count=cnt)
            for pt, cnt in sorted(pain_type_counts.items(), key=lambda x: x[1], reverse=True)
        ]
        sides = [
            AnatomicalSideItem(side=sd.capitalize(), count=cnt)
            for sd, cnt in sorted(side_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        overall_avg_pain = (
            round(sum(s.pain_score for s in symptoms) / total_symptoms, 1) if total_symptoms > 0 else 0.0
        )

        return SymptomAnalyticsResponse(
            period=period,
            date_range=DateRangeInfo(
                start_date=start_str,
                end_date=end_str,
                total_days=total_days,
            ),
            total_symptoms_logged=total_symptoms,
            active_symptoms_count=active_symptoms,
            resolved_symptoms_count=resolved_symptoms,
            average_pain_score=overall_avg_pain,
            pain_progression=pain_progression,
            symptom_frequency=frequency_list,
            pain_type_distribution=pain_types,
            anatomical_side_distribution=sides,
        )

    # =========================================================================
    # 4. MEDICATION ANALYTICS API
    # =========================================================================

    def get_medication_analytics(
        self, db: Session, user_id: str, period: PeriodType = "7d"
    ) -> MedicationAnalyticsResponse:
        """
        Deep clinical medication analytics:
        - Overall adherence ratio
        - Daily adherence time-series
        - Per-medication compliance breakdown
        - Diurnal slot adherence breakdown (morning, afternoon, evening, night)
        - Inventory stock levels and refill threshold alerts
        """
        start_date, end_date, total_days, date_list = self._get_date_window(period)
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        doses = (
            db.query(Dose)
            .options(joinedload(Dose.medication))
            .filter(
                Dose.user_id == user_id,
                Dose.dose_date >= start_str,
                Dose.dose_date <= end_str,
            )
            .order_by(Dose.dose_date.asc())
            .all()
        )

        medications = (
            db.query(Medication)
            .filter(Medication.user_id == user_id, Medication.is_active == True)
            .all()
        )

        total_sched = len(doses)
        total_taken = sum(1 for d in doses if d.status == "taken")
        total_missed = sum(1 for d in doses if d.status == "missed")
        total_skipped = sum(1 for d in doses if d.status == "skipped")
        overall_adh = round((total_taken / total_sched * 100.0), 1) if total_sched > 0 else 100.0

        # Daily Trend
        doses_by_date = defaultdict(list)
        for d in doses:
            doses_by_date[d.dose_date].append(d)

        daily_trend: List[DailyMedicationPoint] = []
        for cur_dt in date_list:
            d_str = cur_dt.isoformat()
            day_name = cur_dt.strftime("%a")
            d_list = doses_by_date.get(d_str, [])

            sched = len(d_list)
            taken = sum(1 for d in d_list if d.status == "taken")
            missed = sum(1 for d in d_list if d.status == "missed")
            skipped = sum(1 for d in d_list if d.status == "skipped")
            adh = round((taken / sched * 100.0), 1) if sched > 0 else 100.0

            daily_trend.append(
                DailyMedicationPoint(
                    date=d_str,
                    day=day_name,
                    adherence=adh,
                    scheduled=sched,
                    taken=taken,
                    missed=missed,
                    skipped=skipped,
                )
            )

        # Per Medication Compliance
        doses_by_med = defaultdict(list)
        for d in doses:
            doses_by_med[d.medication_id].append(d)

        per_med_list: List[PerMedicationItem] = []
        refill_alerts: List[PerMedicationItem] = []

        for med in medications:
            m_doses = doses_by_med.get(med.id, [])
            m_sched = len(m_doses)
            m_taken = sum(1 for d in m_doses if d.status == "taken")
            m_adh = round((m_taken / m_sched * 100.0), 1) if m_sched > 0 else 100.0
            is_low = med.current_stock <= med.refill_threshold

            item = PerMedicationItem(
                medication_id=med.id,
                name=med.name,
                dosage=med.dosage,
                scheduled_count=m_sched,
                taken_count=m_taken,
                adherence_percentage=m_adh,
                current_stock=med.current_stock,
                refill_threshold=med.refill_threshold,
                is_low_stock=is_low,
            )
            per_med_list.append(item)
            if is_low:
                refill_alerts.append(item)

        # Slot Breakdown
        slot_doses = defaultdict(list)
        for d in doses:
            slot_doses[d.scheduled_slot.lower()].append(d)

        slots = ["morning", "afternoon", "evening", "night"]
        slot_breakdown: List[SlotAdherenceItem] = []
        for s in slots:
            s_list = slot_doses.get(s, [])
            s_sched = len(s_list)
            s_taken = sum(1 for d in s_list if d.status == "taken")
            s_adh = round((s_taken / s_sched * 100.0), 1) if s_sched > 0 else 100.0
            slot_breakdown.append(
                SlotAdherenceItem(
                    slot=s,
                    scheduled=s_sched,
                    taken=s_taken,
                    adherence_percentage=s_adh,
                )
            )

        return MedicationAnalyticsResponse(
            period=period,
            date_range=DateRangeInfo(
                start_date=start_str,
                end_date=end_str,
                total_days=total_days,
            ),
            overall_adherence_percentage=overall_adh,
            total_scheduled=total_sched,
            total_taken=total_taken,
            total_missed=total_missed,
            total_skipped=total_skipped,
            daily_trend=daily_trend,
            per_medication=per_med_list,
            slot_breakdown=slot_breakdown,
            refill_alerts=refill_alerts,
        )

    # =========================================================================
    # 5. HEALTH ANALYTICS EXPORT API (JSON & CSV)
    # =========================================================================

    def export_analytics(
        self,
        db: Session,
        user_id: str,
        period: PeriodType = "7d",
        export_format: str = "json",
    ) -> Any:
        """
        Generate exportable clinical health summary:
        - Structured JSON for client-side document/PDF rendering
        - Flattened CSV for direct download and clinician review
        """
        user = user_repository.get(db, user_id)
        profile = user.profile if user else None

        patient_profile = PatientExportProfile(
            full_name=profile.full_name if profile else "Senior Citizen",
            age=profile.age if profile else 70,
            gender=profile.gender if profile else "Unknown",
            city=profile.city if profile else "Bangalore",
            blood_group=profile.blood_group if profile else None,
            primary_caregiver_name=profile.primary_caregiver_name if profile else None,
            primary_caregiver_phone=profile.primary_caregiver_phone if profile else None,
        )

        overview = self.get_overview(db, user_id, period)
        start_date, end_date, total_days, date_list = self._get_date_window(period)
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        # Fetch checkins and doses in window
        checkins = (
            db.query(CheckIn)
            .filter(
                CheckIn.user_id == user_id,
                CheckIn.checkin_date >= start_str,
                CheckIn.checkin_date <= end_str,
            )
            .all()
        )
        checkins_by_date = {c.checkin_date: c for c in checkins}

        doses = (
            db.query(Dose)
            .filter(
                Dose.user_id == user_id,
                Dose.dose_date >= start_str,
                Dose.dose_date <= end_str,
            )
            .all()
        )
        doses_by_date = defaultdict(list)
        for d in doses:
            doses_by_date[d.dose_date].append(d)

        # Build daily logs
        daily_logs: List[DailyExportLog] = []
        for cur_dt in date_list:
            d_str = cur_dt.isoformat()
            day_name = cur_dt.strftime("%a")

            chk = checkins_by_date.get(d_str)
            d_list = doses_by_date.get(d_str, [])
            sched = len(d_list)
            taken = sum(1 for d in d_list if d.status == "taken")
            adh = round((taken / sched * 100.0), 1) if sched > 0 else 100.0

            bp_str = f"{chk.systolic_bp}/{chk.diastolic_bp}" if chk and chk.systolic_bp and chk.diastolic_bp else None

            daily_logs.append(
                DailyExportLog(
                    date=d_str,
                    day=day_name,
                    checkin_logged=chk is not None,
                    mood=chk.mood if chk else None,
                    sleep_hours=chk.sleep_hours if chk else None,
                    pain_score=chk.pain_score if chk else None,
                    vitals_bp=bp_str,
                    blood_sugar=chk.blood_sugar if chk else None,
                    doses_scheduled=sched,
                    doses_taken=taken,
                    daily_adherence_pct=adh,
                )
            )

        # Active Symptoms
        symptoms = db.query(Symptom).filter(Symptom.user_id == user_id, Symptom.status != "resolved").all()
        active_syms = [
            {
                "id": s.id,
                "symptom": s.symptom_name or s.region_name,
                "region": s.region_name,
                "anatomicalSide": s.anatomical_side,
                "severity": s.pain_score,
                "status": s.status,
                "notes": s.notes,
            }
            for s in symptoms
        ]

        # Active Medications
        medications = db.query(Medication).filter(Medication.user_id == user_id, Medication.is_active == True).all()
        active_meds = [
            {
                "id": m.id,
                "name": m.name,
                "dosage": m.dosage,
                "frequency": m.frequency,
                "instructions": m.instructions,
                "currentStock": m.current_stock,
                "prescribedBy": m.prescribed_by,
            }
            for m in medications
        ]

        # Upcoming Appointments
        now_utc = datetime.now(timezone.utc)
        appointments = (
            db.query(Appointment)
            .filter(
                Appointment.user_id == user_id,
                Appointment.status == "upcoming",
                Appointment.date_time >= now_utc,
            )
            .order_by(Appointment.date_time.asc())
            .all()
        )
        upcoming_apts = [
            {
                "id": a.id,
                "doctor": a.doctor_name,
                "specialty": a.specialty,
                "location": a.clinic_hospital,
                "dateTime": a.date_time.isoformat(),
                "purpose": a.purpose,
            }
            for a in appointments
        ]

        if export_format.lower() == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            # Write metadata header
            writer.writerow(["# Senior Sathi - Health Analytics Export"])
            writer.writerow(["# Patient", patient_profile.full_name, f"Age: {patient_profile.age}", f"City: {patient_profile.city}"])
            writer.writerow(["# Period", period, f"{start_str} to {end_str}"])
            writer.writerow(["# Overall Adherence %", f"{overview.overall_adherence_percentage}%"])
            writer.writerow(["# Check-in Completion %", f"{overview.checkin_completion_rate}%"])
            writer.writerow([])
            # Write table header
            writer.writerow([
                "Date",
                "Day",
                "CheckIn_Logged",
                "Mood",
                "Sleep_Hours",
                "Pain_Score",
                "Blood_Pressure",
                "Blood_Sugar",
                "Doses_Scheduled",
                "Doses_Taken",
                "Daily_Adherence_Pct",
            ])
            for log in daily_logs:
                writer.writerow([
                    log.date,
                    log.day,
                    "Yes" if log.checkin_logged else "No",
                    log.mood or "-",
                    log.sleep_hours if log.sleep_hours is not None else "-",
                    log.pain_score if log.pain_score is not None else "-",
                    log.vitals_bp or "-",
                    log.blood_sugar if log.blood_sugar is not None else "-",
                    log.doses_scheduled,
                    log.doses_taken,
                    f"{log.daily_adherence_pct}%",
                ])
            return output.getvalue()

        return HealthExportResponse(
            report_title="Senior Sathi - Comprehensive Clinical Health Summary",
            generated_at=datetime.now(timezone.utc),
            patient=patient_profile,
            period=period,
            date_range=DateRangeInfo(
                start_date=start_str,
                end_date=end_str,
                total_days=total_days,
            ),
            overview_metrics={
                "overallAdherencePercentage": overview.overall_adherence_percentage,
                "totalDosesScheduled": overview.total_doses_scheduled,
                "totalDosesTaken": overview.total_doses_taken,
                "checkinCompletionRate": overview.checkin_completion_rate,
                "totalCheckinsLogged": overview.total_checkins_logged,
                "averageSleepHours": overview.average_sleep_hours,
                "meanPainScore": overview.mean_pain_score,
            },
            daily_logs=daily_logs,
            active_symptoms=active_syms,
            active_medications=active_meds,
            upcoming_appointments=upcoming_apts,
            clinical_observations=overview.clinical_observations,
        )

    # =========================================================================
    # Helper: Factual Clinical Observations
    # =========================================================================

    def _generate_clinical_observations(
        self,
        period: str,
        adherence: float,
        total_sched: int,
        checkin_rate: float,
        avg_sleep: float,
        mean_pain: float,
        has_checkins: bool,
    ) -> List[str]:
        obs = []

        # Adherence Observation
        if total_sched > 0:
            if adherence >= 90.0:
                obs.append(f"Medication adherence is optimal at {adherence}% across the {period} window.")
            elif adherence >= 75.0:
                obs.append(f"Medication adherence is moderate at {adherence}%. Closer adherence routine recommended.")
            else:
                obs.append(f"Medication adherence is below target at {adherence}%. Reviewing medication schedule with caregiver advised.")
        else:
            obs.append("No active scheduled medication doses were required during this period.")

        # Check-in Consistency Observation
        if checkin_rate >= 80.0:
            obs.append(f"Daily health check-in consistency is high ({checkin_rate}% completion).")
        elif checkin_rate > 0:
            obs.append(f"Daily check-in consistency was {checkin_rate}%. Routine morning check-ins encouraged.")

        # Sleep Observation
        if has_checkins:
            if avg_sleep >= 7.0:
                obs.append(f"Sleep duration is sound, averaging {avg_sleep} hours per night.")
            elif avg_sleep >= 5.5:
                obs.append(f"Average sleep duration is slightly reduced ({avg_sleep} hrs/night). Monitor bedtime routine.")
            elif avg_sleep > 0:
                obs.append(f"Reduced sleep recorded averaging {avg_sleep} hours per night.")

        # Discomfort / Pain Observation
        if has_checkins:
            if mean_pain <= 3.0:
                obs.append(f"Reported discomfort is mild, averaging {mean_pain}/10 across daily check-ins.")
            elif mean_pain <= 6.0:
                obs.append(f"Moderate discomfort reported averaging {mean_pain}/10 across daily evaluations.")
            else:
                obs.append(f"Elevated discomfort levels reported averaging {mean_pain}/10. Consult physician if persistent.")
        else:
            obs.append(f"No daily wellness check-ins logged during this {period} window.")

        return obs


analytics_service = AnalyticsService()

