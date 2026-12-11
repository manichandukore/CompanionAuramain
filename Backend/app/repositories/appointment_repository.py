from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.appointment import Appointment
from app.repositories.base import BaseRepository


class AppointmentRepository(BaseRepository[Appointment, Any, Any]):
    def __init__(self):
        super().__init__(Appointment)

    def get_by_id_and_user(
        self, db: Session, appointment_id: str, user_id: str
    ) -> Optional[Appointment]:
        return (
            db.query(Appointment)
            .filter(Appointment.id == appointment_id, Appointment.user_id == user_id)
            .first()
        )

    def list_by_user(
        self,
        db: Session,
        user_id: str,
        status: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Appointment]:
        query = db.query(Appointment).filter(Appointment.user_id == user_id)

        if status:
            query = query.filter(Appointment.status == status)
        if start_date:
            query = query.filter(Appointment.date_time >= start_date)
        if end_date:
            query = query.filter(Appointment.date_time <= end_date)

        return (
            query.order_by(Appointment.date_time.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )


appointment_repository = AppointmentRepository()

