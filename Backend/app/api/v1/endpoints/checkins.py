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
)
from app.services.check_in_service import check_in_service

router = APIRouter(tags=["Daily Health Check-Ins"])


@router.get(
    "/checkins",
    response_model=List[CheckInResponse],
    summary="List Daily Health Check-Ins",
    description="Retrieve historical daily check-ins for the authenticated elder user.",
)
def list_checkins(
    start_date: Optional[str] = Query(None, description="Start date filter YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End date filter YYYY-MM-DD"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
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
    "/checkins",
    response_model=CheckInResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save Daily Check-In",
    description="Record today's wellness check-in (mood, sleep, energy, vitals, pain score, hydration). Upserts if already exists for date/slot.",
)
def create_checkin(
    payload: CheckInCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return check_in_service.save_checkin(
        db=db,
        user_id=current_user.id,
        data=payload,
    )


@router.get(
    "/checkins/{id}",
    response_model=CheckInResponse,
    summary="Get Check-In by ID",
    description="Fetch a specific check-in record with ownership validation.",
)
def get_checkin(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return check_in_service.get_checkin(
        db=db,
        user_id=current_user.id,
        checkin_id=id,
    )


@router.patch(
    "/checkins/{id}",
    response_model=CheckInResponse,
    summary="Update Check-In",
    description="Partially update a previously recorded check-in.",
)
def update_checkin(
    id: str,
    payload: CheckInUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return check_in_service.update_checkin(
        db=db,
        user_id=current_user.id,
        checkin_id=id,
        data=payload,
    )

