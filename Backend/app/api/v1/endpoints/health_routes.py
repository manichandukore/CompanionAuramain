from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.check_in import (
    CheckInCreateRequest,
    CheckInUpdateRequest,
    CheckInResponse,
    WellnessSummaryResponse,
)
from app.schemas.symptom import (
    SymptomCreateRequest,
    SymptomUpdateRequest,
    SymptomResolveRequest,
    SymptomResponse,
    SymptomHistoryResponse,
)
from app.services.check_in_service import check_in_service
from app.services.symptom_service import symptom_service

router = APIRouter(prefix="/health", tags=["Health & Analytics Compatibility"])


# 1. Check-Ins Compatibility Endpoints
@router.get(
    "/check-ins",
    response_model=List[CheckInResponse],
    summary="List Check-Ins (Frontend Route)",
)
def get_health_checkins(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    limit: int = Query(100),
    offset: int = Query(0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return check_in_service.list_checkins(
        db=db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/check-ins",
    response_model=CheckInResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save Check-In (Frontend Route)",
)
def save_health_checkin(
    payload: CheckInCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return check_in_service.save_checkin(
        db=db,
        user_id=current_user.id,
        data=payload,
    )


# 2. Symptoms Compatibility Endpoints
@router.get(
    "/symptoms",
    response_model=List[SymptomResponse],
    summary="List Symptoms (Frontend Route)",
)
def get_health_symptoms(
    status: Optional[str] = Query(None),
    region_id: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return symptom_service.list_symptoms(
        db=db,
        user_id=current_user.id,
        status_filter=status,
        region_id=region_id,
        source=source,
    )


@router.post(
    "/symptoms",
    response_model=SymptomResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Symptom (Frontend Route)",
)
def add_health_symptom(
    payload: SymptomCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return symptom_service.record_symptom(
        db=db,
        user_id=current_user.id,
        data=payload,
        source=payload.source,
        changed_by="patient",
    )


@router.patch(
    "/symptoms/{id}",
    response_model=SymptomResponse,
    summary="Update Symptom (Frontend Route)",
)
def update_health_symptom(
    id: str,
    payload: SymptomUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return symptom_service.update_symptom(
        db=db,
        user_id=current_user.id,
        symptom_id=id,
        data=payload,
        changed_by="patient",
    )


@router.delete(
    "/symptoms/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Symptom (Frontend Route)",
)
def delete_health_symptom(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    symptom_service.delete_symptom(db=db, user_id=current_user.id, symptom_id=id)
    return None


@router.post(
    "/symptoms/{id}/resolve",
    response_model=SymptomResponse,
    summary="Resolve Symptom (Frontend Route)",
)
def resolve_health_symptom(
    id: str,
    payload: Optional[SymptomResolveRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notes = payload.notes if payload else None
    return symptom_service.resolve_symptom(
        db=db,
        user_id=current_user.id,
        symptom_id=id,
        notes=notes,
        changed_by="patient",
    )


# 3. Wellness Summary & Analytics
@router.get(
    "/analytics",
    response_model=WellnessSummaryResponse,
    summary="Get Wellness Summary & Analytics",
    description="Calculates adherence, average sleep, pain scores, and clinical observations for 7d, 30d, or 90d.",
)
def get_wellness_analytics(
    period: str = Query("7d", pattern="^(7d|30d|90d)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return check_in_service.get_wellness_summary(db=db, user_id=current_user.id, period=period)

