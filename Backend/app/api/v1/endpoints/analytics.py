from typing import Literal
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    HealthExportResponse,
    MedicationAnalyticsResponse,
    PeriodType,
    SymptomAnalyticsResponse,
)
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/analytics", tags=["Health Analytics"])


@router.get(
    "/overview",
    response_model=AnalyticsOverviewResponse,
    summary="Get Holistic Health Analytics Overview",
    description=(
        "Retrieve aggregated adherence trends, sleep & pain dual trends, mood distributions, "
        "and factual clinical observations for 7-day, 30-day, or 90-day periods (chart-ready for React Recharts)."
    ),
)
def get_analytics_overview(
    period: PeriodType = Query("7d", description="Evaluation date range: 7d, 30d, or 90d"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.get_overview(db=db, user_id=current_user.id, period=period)


@router.get(
    "/symptoms",
    response_model=SymptomAnalyticsResponse,
    summary="Get Symptom Progression & Frequency Analytics",
    description=(
        "Retrieve daily pain progression time-series, symptom frequency percentages, "
        "pain type distribution, and anatomical side distribution."
    ),
)
def get_symptom_analytics(
    period: PeriodType = Query("7d", description="Evaluation date range: 7d, 30d, or 90d"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.get_symptom_analytics(db=db, user_id=current_user.id, period=period)


@router.get(
    "/medications",
    response_model=MedicationAnalyticsResponse,
    summary="Get Medication Adherence & Stock Analytics",
    description=(
        "Retrieve daily adherence ratio trends, per-medication compliance breakdown, "
        "slot compliance (morning, afternoon, evening, night), and low-stock refill threshold alerts."
    ),
)
def get_medication_analytics(
    period: PeriodType = Query("7d", description="Evaluation date range: 7d, 30d, or 90d"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.get_medication_analytics(db=db, user_id=current_user.id, period=period)


@router.get(
    "/export",
    summary="Export Comprehensive Clinical Health Summary",
    description="Export patient profile, daily wellness logs, active symptoms, medications, and observations in JSON or CSV format.",
)
def export_health_analytics(
    period: PeriodType = Query("7d", description="Evaluation date range: 7d, 30d, or 90d"),
    format: Literal["json", "csv"] = Query("json", description="Export file format: json or csv"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = analytics_service.export_analytics(
        db=db, user_id=current_user.id, period=period, export_format=format
    )

    if format.lower() == "csv":
        return Response(
            content=result,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="senior_sathi_analytics_{period}.csv"'},
        )

    return result

