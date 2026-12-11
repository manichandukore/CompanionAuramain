from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Body, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.emergency import (
    DailySummaryPreviewResponse,
    DailySummarySendRequest,
    DailySummarySendResponse,
    EmergencyContactCreateRequest,
    EmergencyContactResponse,
    EmergencyContactUpdateRequest,
    EmergencyGuidance,
    SOSEventCreateRequest,
    SOSEventResponse,
)
from app.services.emergency_service import emergency_service

router = APIRouter(tags=["Emergency Contacts & Manual SOS"])


# -------------------------------------------------------------
# Deterministic Emergency Guidance
# -------------------------------------------------------------

@router.get(
    "/emergency-guidance",
    response_model=EmergencyGuidance,
    summary="Get Emergency Guidance & Hotlines",
    description="Retrieve deterministic, rule-based emergency hotlines and red-flag guidance (independent of LLM).",
)
@router.get(
    "/emergency/guidance",
    response_model=EmergencyGuidance,
    include_in_schema=False,
)
def get_emergency_guidance():
    return emergency_service.get_emergency_guidance()


# -------------------------------------------------------------
# Emergency Contacts Endpoints
# -------------------------------------------------------------

@router.get(
    "/emergency-contacts",
    response_model=List[EmergencyContactResponse],
    summary="List Emergency Contacts",
    description="Retrieve all emergency contacts and caregivers for the authenticated senior user.",
)
@router.get(
    "/emergency/contacts",
    response_model=List[EmergencyContactResponse],
    include_in_schema=False,
)
def list_emergency_contacts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.list_contacts(db=db, user_id=current_user.id)


@router.post(
    "/emergency-contacts",
    response_model=EmergencyContactResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Emergency Contact",
    description="Register an emergency caregiver or doctor contact. Designating primary automatically unsets any prior primary.",
)
@router.post(
    "/emergency/contacts",
    response_model=EmergencyContactResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def add_emergency_contact(
    request: EmergencyContactCreateRequest,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req)
    user_agent = req.headers.get("User-Agent")
    return emergency_service.create_contact(
        db=db,
        user_id=current_user.id,
        request=request,
        ip_address=ip_address,
        user_agent=user_agent,
    )


# -------------------------------------------------------------
# Daily Health Summary Preview & Email Dispatch
# (Declared before /{contact_id} parameterized routes)
# -------------------------------------------------------------

@router.get(
    "/emergency-contacts/daily-summary",
    response_model=DailySummaryPreviewResponse,
    summary="Preview Today's Health Summary",
    description="Aggregate today's medications, check-in vitals, pain logs/changes/resolutions, medical reports, appointments, and Aura AI chatbot activity.",
)
@router.get(
    "/emergency/daily-summary",
    response_model=DailySummaryPreviewResponse,
    include_in_schema=False,
)
def get_daily_summary_preview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.get_daily_summary_preview(
        db=db,
        user_id=current_user.id,
    )


@router.post(
    "/emergency-contacts/daily-summary/send",
    response_model=DailySummarySendResponse,
    summary="Send Today's Health Summary by Email",
    description="Compile today's complete health & activity summary and send it via email to registered emergency contacts.",
)
@router.post(
    "/emergency/daily-summary/send",
    response_model=DailySummarySendResponse,
    include_in_schema=False,
)
def send_daily_summary_email(
    payload: Optional[DailySummarySendRequest] = Body(default=None),
    req: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req) if req else None
    user_agent = req.headers.get("User-Agent") if req else None
    return emergency_service.send_daily_summary_email(
        db=db,
        user_id=current_user.id,
        data=payload,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/emergency-contacts/{contact_id}",
    response_model=EmergencyContactResponse,
    summary="Get Emergency Contact by ID",
    description="Retrieve a single emergency contact by unique ID.",
)
@router.get(
    "/emergency/contacts/{contact_id}",
    response_model=EmergencyContactResponse,
    include_in_schema=False,
)
def get_emergency_contact(
    contact_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.get_contact(
        db=db,
        user_id=current_user.id,
        contact_id=contact_id,
    )


@router.patch(
    "/emergency-contacts/{contact_id}",
    response_model=EmergencyContactResponse,
    summary="Update Emergency Contact",
    description="Update emergency contact details or toggle primary caregiver status.",
)
@router.patch(
    "/emergency/contacts/{contact_id}",
    response_model=EmergencyContactResponse,
    include_in_schema=False,
)
def update_emergency_contact(
    contact_id: str,
    request: EmergencyContactUpdateRequest,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req)
    user_agent = req.headers.get("User-Agent")
    return emergency_service.update_contact(
        db=db,
        user_id=current_user.id,
        contact_id=contact_id,
        request=request,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.delete(
    "/emergency-contacts/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Emergency Contact",
    description="Remove an emergency contact from the senior's profile.",
)
@router.delete(
    "/emergency/contacts/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    include_in_schema=False,
)
def delete_emergency_contact(
    contact_id: str,
    req: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req)
    user_agent = req.headers.get("User-Agent")
    emergency_service.delete_contact(
        db=db,
        user_id=current_user.id,
        contact_id=contact_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return None


# -------------------------------------------------------------
# Manual SOS Event Logging Endpoints
# -------------------------------------------------------------

@router.post(
    "/sos-events",
    response_model=SOSEventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger Manual SOS Event",
    description="Explicitly record a manual SOS event in the local health journal. Strictly creates an in-app record; does NOT dispatch automated telephony or emergency services.",
)
@router.post(
    "/emergency/sos",
    response_model=SOSEventResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def trigger_manual_sos(
    request: Optional[SOSEventCreateRequest] = None,
    background_tasks: BackgroundTasks = None,
    req: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = request or SOSEventCreateRequest()
    ip_address = get_client_ip(req) if req else None
    user_agent = req.headers.get("User-Agent") if req else None
    return emergency_service.trigger_sos(
        db=db,
        user_id=current_user.id,
        request=payload,
        background_tasks=background_tasks,
        ip_address=ip_address,
        user_agent=user_agent,
    )


@router.get(
    "/sos-events",
    response_model=List[SOSEventResponse],
    summary="List Manual SOS Events",
    description="Retrieve historical manual SOS events and status history for the authenticated senior user.",
)
@router.get(
    "/emergency/events",
    response_model=List[SOSEventResponse],
    include_in_schema=False,
)
def list_sos_events(
    status: Optional[str] = Query(None, description="Filter by status: active, caregiver_acknowledged, resolved, test_call"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.list_sos_events(
        db=db,
        user_id=current_user.id,
        status_filter=status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/sos-events/{event_id}/resolve",
    response_model=SOSEventResponse,
    summary="Resolve SOS Event",
    description="Mark an active SOS event as resolved with optional post-incident notes.",
)
@router.post(
    "/emergency/events/{event_id}/resolve",
    response_model=SOSEventResponse,
    include_in_schema=False,
)
def resolve_sos_event(
    event_id: str,
    notes: Optional[str] = Body(None, embed=True),
    req: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(req) if req else None
    user_agent = req.headers.get("User-Agent") if req else None
    return emergency_service.resolve_sos_event(
        db=db,
        user_id=current_user.id,
        event_id=event_id,
        notes=notes,
        ip_address=ip_address,
        user_agent=user_agent,
    )


