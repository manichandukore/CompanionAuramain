from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.appointment import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentUpdateRequest,
)
from app.services.appointment_service import appointment_service

router = APIRouter(prefix="/appointments", tags=["Doctor Appointments"])


@router.get(
    "",
    response_model=List[AppointmentResponse],
    summary="List Doctor Appointments",
    description="Retrieve all doctor appointments for the authenticated senior user with optional status and date filters.",
)
def list_appointments(
    status: Optional[str] = Query(None, description="Filter by status: upcoming, completed, cancelled"),
    start_date: Optional[datetime] = Query(None, description="Start date filter"),
    end_date: Optional[datetime] = Query(None, description="End date filter"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return appointment_service.list_appointments(
        db=db,
        user_id=current_user.id,
        status_filter=status,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Doctor Appointment",
    description="Schedule a doctor appointment with doctor details, clinic location, date/time, and follow-up reminders.",
)
def create_appointment(
    request: AppointmentCreateRequest,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req)
    user_agent = req.headers.get("User-Agent")
    return appointment_service.create_appointment(
        db=db,
        user_id=current_user.id,
        request=request,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse,
    summary="Get Doctor Appointment by ID",
    description="Retrieve a single appointment record by its unique ID.",
)
def get_appointment(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return appointment_service.get_appointment(
        db=db,
        user_id=current_user.id,
        appointment_id=appointment_id,
    )


@router.patch(
    "/{appointment_id}",
    response_model=AppointmentResponse,
    summary="Update Doctor Appointment",
    description="Update appointment details, doctor information, reschedule time, or mark completed/cancelled.",
)
def update_appointment(
    appointment_id: str,
    request: AppointmentUpdateRequest,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req)
    user_agent = req.headers.get("User-Agent")
    return appointment_service.update_appointment(
        db=db,
        user_id=current_user.id,
        appointment_id=appointment_id,
        request=request,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.delete(
    "/{appointment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Doctor Appointment",
    description="Delete an appointment record and associated follow-up reminders.",
)
def delete_appointment(
    appointment_id: str,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req)
    user_agent = req.headers.get("User-Agent")
    appointment_service.delete_appointment(
        db=db,
        user_id=current_user.id,
        appointment_id=appointment_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return None

