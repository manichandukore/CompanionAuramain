from typing import Any, Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.medication import Dose, Medication, Schedule
from app.repositories.base import BaseRepository


class MedicationRepository(BaseRepository[Medication, Any, Any]):
    def __init__(self):
        super().__init__(Medication)

    def get_by_id_and_user(self, db: Session, medication_id: str, user_id: str) -> Optional[Medication]:
        return (
            db.query(Medication)
            .filter(Medication.id == medication_id, Medication.user_id == user_id)
            .first()
        )

    def list_by_user(self, db: Session, user_id: str, is_active: Optional[bool] = None) -> List[Medication]:
        query = db.query(Medication).filter(Medication.user_id == user_id)
        if is_active is not None:
            query = query.filter(Medication.is_active == is_active)
        return query.order_by(Medication.name.asc()).all()


class ScheduleRepository(BaseRepository[Schedule, Any, Any]):
    def __init__(self):
        super().__init__(Schedule)

    def list_by_medication(self, db: Session, medication_id: str) -> List[Schedule]:
        return (
            db.query(Schedule)
            .filter(Schedule.medication_id == medication_id)
            .order_by(Schedule.scheduled_time.asc())
            .all()
        )

    def list_active_by_user(self, db: Session, user_id: str) -> List[Schedule]:
        return (
            db.query(Schedule)
            .join(Medication, Schedule.medication_id == Medication.id)
            .filter(
                Schedule.user_id == user_id,
                Schedule.is_active == True,
                Medication.is_active == True,
            )
            .order_by(Schedule.scheduled_time.asc())
            .all()
        )

    def delete_by_medication(self, db: Session, medication_id: str) -> None:
        db.query(Schedule).filter(Schedule.medication_id == medication_id).delete(synchronize_session=False)


class DoseRepository(BaseRepository[Dose, Any, Any]):
    def __init__(self):
        super().__init__(Dose)

    def get_by_id_and_user(self, db: Session, dose_id: str, user_id: str) -> Optional[Dose]:
        return (
            db.query(Dose)
            .filter(Dose.id == dose_id, Dose.user_id == user_id)
            .first()
        )

    def get_existing_dose(
        self, db: Session, user_id: str, medication_id: str, schedule_id: str, dose_date: str
    ) -> Optional[Dose]:
        return (
            db.query(Dose)
            .filter(
                Dose.user_id == user_id,
                Dose.medication_id == medication_id,
                Dose.schedule_id == schedule_id,
                Dose.dose_date == dose_date,
            )
            .first()
        )

    def list_by_user_and_date(self, db: Session, user_id: str, dose_date: str) -> List[Dose]:
        return (
            db.query(Dose)
            .filter(Dose.user_id == user_id, Dose.dose_date == dose_date)
            .order_by(Dose.scheduled_time.asc())
            .all()
        )

    def list_by_user_range(
        self, db: Session, user_id: str, start_date: str, end_date: str, medication_id: Optional[str] = None
    ) -> List[Dose]:
        query = db.query(Dose).filter(
            Dose.user_id == user_id,
            Dose.dose_date >= start_date,
            Dose.dose_date <= end_date,
        )
        if medication_id:
            query = query.filter(Dose.medication_id == medication_id)
        return query.order_by(Dose.dose_date.desc(), Dose.scheduled_time.asc()).all()

    def list_all_by_user(
        self,
        db: Session,
        user_id: str,
        medication_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dose]:
        query = db.query(Dose).filter(Dose.user_id == user_id)
        if medication_id:
            query = query.filter(Dose.medication_id == medication_id)
        if status:
            query = query.filter(Dose.status == status)
        return query.order_by(Dose.dose_date.desc(), Dose.scheduled_time.asc()).offset(offset).limit(limit).all()

    def count_by_status(
        self, db: Session, user_id: str, start_date: str, end_date: str, medication_id: Optional[str] = None
    ) -> Dict[str, int]:
        query = db.query(Dose.status, func.count(Dose.id)).filter(
            Dose.user_id == user_id,
            Dose.dose_date >= start_date,
            Dose.dose_date <= end_date,
        )
        if medication_id:
            query = query.filter(Dose.medication_id == medication_id)
        counts = dict(query.group_by(Dose.status).all())
        return {
            "taken": counts.get("taken", 0),
            "missed": counts.get("missed", 0),
            "skipped": counts.get("skipped", 0),
            "pending": counts.get("pending", 0),
        }


medication_repository = MedicationRepository()
schedule_repository = ScheduleRepository()
dose_repository = DoseRepository()

