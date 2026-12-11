from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.reminder import (
    NotificationResponse,
    NotificationUpdateRequest,
    ReminderCreateRequest,
    ReminderResponse,
    ReminderUpdateRequest,
)
from app.services.reminder_service import reminder_service

router = APIRouter(tags=["Reminders & Notifications"])


# ==============================================================================
# REMINDER ENDPOINTS
# ==============================================================================

@router.get(
    "/reminders",
    response_model=List[ReminderResponse],
    summary="List Reminders",
    description="Retrieve scheduled in-app reminders for the authenticated elder.",
)
def list_reminders(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return reminder_service.list_reminders(
        db=db, user_id=current_user.id, is_active=is_active
    )


@router.post(
    "/reminders",
    response_model=ReminderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Reminder",
    description="Create a new timezone-aware in-app reminder (medication, check_in, appointment, water, custom).",
)
def create_reminder(
    payload: ReminderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return reminder_service.create_reminder(
        db=db, user_id=current_user.id, data=payload
    )


@router.patch(
    "/reminders/{id}",
    response_model=ReminderResponse,
    summary="Update Reminder",
    description="Update reminder time, title, days of week, or active state.",
)
def update_reminder(
    id: str,
    payload: ReminderUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return reminder_service.update_reminder(
        db=db, user_id=current_user.id, reminder_id=id, data=payload
    )


@router.delete(
    "/reminders/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Reminder",
    description="Remove an existing reminder.",
)
def delete_reminder(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reminder_service.delete_reminder(
        db=db, user_id=current_user.id, reminder_id=id
    )
    return None


# ==============================================================================
# NOTIFICATION ENDPOINTS
# ==============================================================================

@router.get(
    "/notifications",
    response_model=List[NotificationResponse],
    summary="List In-App Notifications",
    description="Retrieve in-app notifications (alerts, reminders, system updates) for the elder.",
)
def list_notifications(
    is_read: Optional[bool] = Query(None, description="Filter by read/unread status"),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return reminder_service.list_notifications(
        db=db, user_id=current_user.id, is_read=is_read, limit=limit
    )


@router.patch(
    "/notifications/{id}",
    response_model=NotificationResponse,
    summary="Update Notification Status",
    description="Mark in-app notification as read.",
)
def update_notification(
    id: str,
    payload: NotificationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return reminder_service.update_notification(
        db=db, user_id=current_user.id, notification_id=id, is_read=payload.is_read
    )

