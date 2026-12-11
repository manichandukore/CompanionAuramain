from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.symptom import (
    BodyRegionResponse,
    SymptomCreateRequest,
    SymptomUpdateRequest,
    SymptomResolveRequest,
    SymptomResponse,
    SymptomHistoryResponse,
)
from app.services.symptom_service import symptom_service

router = APIRouter(tags=["Symptoms & Body Map"])


@router.get(
    "/body-regions",
    response_model=List[BodyRegionResponse],
    summary="List Anatomical Body Regions",
    description="Retrieve all 26 stable anatomical regions with coordinates, SVG path IDs, and view orientations.",
)
def get_body_regions(db: Session = Depends(get_db)):
    return symptom_service.get_body_regions(db)


@router.get(
    "/symptoms",
    response_model=List[SymptomResponse],
    summary="List Active & Historical Symptoms",
    description="Retrieve self-reported symptoms for the authenticated elder with optional status/region filters.",
)
def list_symptoms(
    status: Optional[str] = Query(None, description="Filter by status: monitoring, attention, resolved"),
    region_id: Optional[str] = Query(None, description="Filter by anatomical region ID"),
    source: Optional[str] = Query(None, description="Filter by entry source: manual_entry, aura_chat, check_in"),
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
    summary="Record New Symptom",
    description="Record a new self-reported symptom. Clinically safe: does not infer diagnosis from pain severity.",
)
def create_symptom(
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


@router.get(
    "/symptoms/{id}",
    response_model=SymptomResponse,
    summary="Get Symptom Details",
    description="Fetch a specific symptom record by UUID with ownership verification.",
)
def get_symptom(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return symptom_service.get_symptom(db=db, user_id=current_user.id, symptom_id=id)


@router.patch(
    "/symptoms/{id}",
    response_model=SymptomResponse,
    summary="Update Symptom",
    description="Update symptom attributes (severity, pain type, notes). Changes append to the audit history.",
)
def update_symptom(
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
    summary="Delete Symptom",
    description="Delete a symptom record and its associated history cascade.",
)
def delete_symptom(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    symptom_service.delete_symptom(db=db, user_id=current_user.id, symptom_id=id)
    return None


@router.post(
    "/symptoms/{id}/resolve",
    response_model=SymptomResponse,
    summary="Resolve Symptom",
    description="Mark a symptom as clinically resolved with timestamp and transition history.",
)
def resolve_symptom(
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


@router.get(
    "/symptoms/{id}/history",
    response_model=List[SymptomHistoryResponse],
    summary="Get Symptom Transition History",
    description="Retrieve the chronological progression and audit trail for a specific symptom.",
)
def get_symptom_history(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return symptom_service.get_symptom_history(db=db, user_id=current_user.id, symptom_id=id)

