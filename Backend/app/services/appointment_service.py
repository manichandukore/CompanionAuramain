import logging
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.reminder import Notification, Reminder
from app.repositories.appointment_repository import appointment_repository
from app.repositories.audit_repository import audit_repository
from app.schemas.appointment import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentUpdateRequest,
)

logger = logging.getLogger("senior_sathi.appointments")


class AppointmentService:
    """Business service for senior citizen doctor appointments and consultations."""

    def create_appointment(
        self,
        db: Session,
        user_id: str,
        request: AppointmentCreateRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AppointmentResponse:
        appointment = Appointment(
            user_id=user_id,
            doctor_name=request.doctor_name.strip(),
            specialty=request.specialty.strip(),
            clinic_hospital=request.clinic_hospital.strip(),
            date_time=request.date_time,
            appointment_type=request.appointment_type,
            status=request.status,
            purpose=request.purpose.strip(),
            follow_up_reminder=request.follow_up_reminder,
            notes=request.notes.strip() if request.notes else None,
            prescriptions_provided=request.prescriptions_provided or [],
        )
        db.add(appointment)
        db.commit()
        db.refresh(appointment)

        # Register in-app follow-up reminder if enabled and appointment is upcoming
        if appointment.follow_up_reminder and appointment.status == "upcoming":
            try:
                time_str = appointment.date_time.strftime("%H:%M")
                reminder = Reminder(
                    user_id=user_id,
                    reminder_type="appointment",
                    title=f"Dr. {appointment.doctor_name} ({appointment.clinic_hospital})",
                    scheduled_time=time_str,
                    days_of_week=[appointment.date_time.weekday()],
                    is_active=True,
                )
                db.add(reminder)

                notification = Notification(
                    user_id=user_id,
                    title=f"Appointment Booked: Dr. {appointment.doctor_name}",
                    message=(
                        f"Appointment confirmed for {appointment.date_time.strftime('%b %d, %Y at %I:%M %p')} "
                        f"at {appointment.clinic_hospital}."
                    ),
                    category="reminder",
                    priority="normal",
                    is_read=False,
                    action_url="/appointments",
                )
                db.add(notification)
                db.commit()
            except Exception as e:
                logger.warning("Could not create reminder/notification for appointment %s: %s", appointment.id, str(e))
                db.rollback()

        audit_repository.log(
            db,
            action="APPOINTMENT_CREATED",
            entity_type="appointments",
            entity_id=appointment.id,
            user_id=user_id,
            details={
                "doctor": appointment.doctor_name,
                "date_time": appointment.date_time.isoformat(),
                "clinic_hospital": appointment.clinic_hospital,
            },
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return AppointmentResponse.model_validate(appointment)

    def get_appointment(
        self, db: Session, user_id: str, appointment_id: str
    ) -> AppointmentResponse:
        appointment = appointment_repository.get_by_id_and_user(db, appointment_id, user_id)
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment record not found or access denied",
            )
        return AppointmentResponse.model_validate(appointment)

    def list_appointments(
        self,
        db: Session,
        user_id: str,
        status_filter: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AppointmentResponse]:
        items = appointment_repository.list_by_user(
            db,
            user_id=user_id,
            status=status_filter,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
        return [AppointmentResponse.model_validate(item) for item in items]

    def update_appointment(
        self,
        db: Session,
        user_id: str,
        appointment_id: str,
        request: AppointmentUpdateRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AppointmentResponse:
        appointment = appointment_repository.get_by_id_and_user(db, appointment_id, user_id)
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment record not found or access denied",
            )

        update_data = request.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if hasattr(appointment, key) and value is not None:
                setattr(appointment, key, value)

        db.add(appointment)
        db.commit()
        db.refresh(appointment)

        audit_repository.log(
            db,
            action="APPOINTMENT_UPDATED",
            entity_type="appointments",
            entity_id=appointment.id,
            user_id=user_id,
            details=update_data,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return AppointmentResponse.model_validate(appointment)

    def delete_appointment(
        self,
        db: Session,
        user_id: str,
        appointment_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        appointment = appointment_repository.get_by_id_and_user(db, appointment_id, user_id)
        if not appointment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Appointment record not found or access denied",
            )

        db.delete(appointment)
        db.commit()

        audit_repository.log(
            db,
            action="APPOINTMENT_DELETED",
            entity_type="appointments",
            entity_id=appointment_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )


appointment_service = AppointmentService()

