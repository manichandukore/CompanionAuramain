from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.medication import (
    AdherenceSummaryResponse,
    DoseResponse,
    DoseSnoozeRequest,
    DoseUpdateRequest,
    DueMedicationReminderResponse,
    MedicationCreateRequest,
    MedicationResponse,
    MedicationUpdateRequest,
)
from app.services.medication_service import medication_service

router = APIRouter(tags=["Medications & Dose Adherence"])


# ==============================================================================
# MEDICATION CATALOG ENDPOINTS
# ==============================================================================

@router.get(
    "/medications",
    response_model=List[MedicationResponse],
    summary="List Medications",
    description="Retrieve all prescriptions and medications for the authenticated elder user with refill estimates.",
)
def list_medications(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.list_medications(
        db=db, user_id=current_user.id, is_active=is_active
    )


@router.post(
    "/medications",
    response_model=MedicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Medication",
    description="Add a new prescription, diurnal schedules, and auto-generate today's doses and in-app reminders.",
)
def create_medication(
    payload: MedicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.create_medication(
        db=db, user_id=current_user.id, data=payload
    )


@router.get(
    "/medications/{id}",
    response_model=MedicationResponse,
    summary="Get Medication by ID",
    description="Fetch medication details, schedules, stock counts, and refill run-out estimates.",
)
def get_medication(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.get_medication(
        db=db, user_id=current_user.id, medication_id=id
    )


@router.patch(
    "/medications/{id}",
    response_model=MedicationResponse,
    summary="Update Medication",
    description="Update medication attributes, stock counts, refill thresholds, or scheduled times.",
)
def update_medication(
    id: str,
    payload: MedicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.update_medication(
        db=db, user_id=current_user.id, medication_id=id, data=payload
    )


@router.delete(
    "/medications/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Medication",
    description="Delete a medication and cascade-delete its schedules and doses.",
)
def delete_medication(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    medication_service.delete_medication(
        db=db, user_id=current_user.id, medication_id=id
    )
    return None


# ==============================================================================
# DOSE MANAGEMENT & ADHERENCE ENDPOINTS
# ==============================================================================

@router.get(
    "/medication-doses",
    response_model=List[DoseResponse],
    summary="List Medication Doses",
    description="Retrieve scheduled dose occurrences for a date (defaults to today) with optional filters.",
)
def list_doses(
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD or 'today'"),
    medication_id: Optional[str] = Query(None, description="Filter by medication ID"),
    status: Optional[str] = Query(None, description="Filter by status: taken, missed, skipped, pending"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.get_doses(
        db=db,
        user_id=current_user.id,
        date_str=date,
        medication_id=medication_id,
        status_filter=status,
    )


@router.patch(
    "/medication-doses/{id}",
    response_model=DoseResponse,
    summary="Update Dose Status",
    description="Mark dose status ('taken', 'missed', 'skipped', 'pending'). Marking 'taken' decrements inventory and checks refill thresholds.",
)
def update_dose_status(
    id: str,
    payload: DoseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.update_dose_status(
        db=db,
        user_id=current_user.id,
        dose_id=id,
        new_status=payload.status,
        taken_at_str=payload.taken_at,
    )


@router.get(
    "/medications/adherence/summary",
    response_model=AdherenceSummaryResponse,
    summary="Get Medication Adherence Report",
    description="Calculate clinical Medication Adherence Ratio (MAR) over the given lookback window.",
)
def get_adherence_summary(
    days: int = Query(30, ge=1, le=365, description="Lookback window in days"),
    medication_id: Optional[str] = Query(None, description="Optional medication ID filter"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.calculate_adherence(
        db=db, user_id=current_user.id, days=days, medication_id=medication_id
    )


# ==============================================================================
# FRONTEND SERVICE COMPATIBILITY ALIASES
# ==============================================================================

@router.get(
    "/medications/doses/today",
    response_model=List[DoseResponse],
    summary="Today's Doses (Frontend Alias)",
    description="Frontend compatibility endpoint returning today's scheduled doses.",
)
def get_today_doses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.get_doses(
        db=db, user_id=current_user.id, date_str="today"
    )


@router.post(
    "/medications/doses/{id}/status",
    response_model=DoseResponse,
    summary="Mark Dose Status (Frontend Alias)",
    description="Frontend compatibility endpoint accepting POST with status payload.",
)
def mark_dose_status_post(
    id: str,
    payload: DoseUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.update_dose_status(
        db=db,
        user_id=current_user.id,
        dose_id=id,
        new_status=payload.status,
        taken_at_str=payload.taken_at,
    )


@router.get(
    "/medications/reminders/due",
    response_model=List[DueMedicationReminderResponse],
    summary="Get Due Medication Reminders",
    description="Returns active doses due now, overdue today, or ready after snooze expiry in the user's configured timezone.",
)
def get_due_medication_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.get_due_reminders(db=db, user_id=current_user.id)


@router.post(
    "/medications/doses/{id}/snooze",
    response_model=DoseResponse,
    summary="Snooze Medication Dose",
    description="Snoozes a pending medication reminder by the configured interval or custom minutes.",
)
def snooze_medication_dose(
    id: str,
    payload: DoseSnoozeRequest = DoseSnoozeRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.snooze_dose(
        db=db,
        user_id=current_user.id,
        dose_id=id,
        minutes=payload.minutes,
    )


@router.get(
    "/medications/schedule-intelligence",
    response_model=Dict[str, Any],
    summary="Medication Schedule Intelligence Summary",
    description="Deterministic DB-backed next medicine, today/tomorrow doses, taken/missed/due counts.",
)
def get_medication_schedule_intelligence(
    date: Optional[str] = Query(None, description="Target date YYYY-MM-DD, 'today', or 'tomorrow'"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medication_service.get_schedule_intelligence(
        db=db,
        user_id=current_user.id,
        target_date=date,
    )

