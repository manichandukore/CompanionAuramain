from typing import Any, List, Optional
from sqlalchemy.orm import Session
from app.models.symptom import BodyRegion, Symptom, SymptomHistory
from app.repositories.base import BaseRepository


class BodyRegionRepository(BaseRepository[BodyRegion, Any, Any]):
    def __init__(self):
        super().__init__(BodyRegion)

    def list_all(self, db: Session) -> List[BodyRegion]:
        return db.query(BodyRegion).order_by(BodyRegion.name.asc()).all()

    def get_by_code(self, db: Session, region_code: str) -> Optional[BodyRegion]:
        return db.query(BodyRegion).filter(BodyRegion.region_code == region_code.strip()).first()


class SymptomRepository(BaseRepository[Symptom, Any, Any]):
    def __init__(self):
        super().__init__(Symptom)

    def get_by_id_and_user(self, db: Session, symptom_id: str, user_id: str) -> Optional[Symptom]:
        return (
            db.query(Symptom)
            .filter(Symptom.id == symptom_id, Symptom.user_id == user_id)
            .first()
        )

    def list_by_user(
        self,
        db: Session,
        user_id: str,
        status: Optional[str] = None,
        region_id: Optional[str] = None,
        source: Optional[str] = None,
    ) -> List[Symptom]:
        query = db.query(Symptom).filter(Symptom.user_id == user_id)
        if status:
            query = query.filter(Symptom.status == status)
        if region_id:
            query = query.filter(Symptom.region_id == region_id)
        if source:
            query = query.filter(Symptom.source == source)
        return query.order_by(Symptom.logged_at.desc()).all()


class SymptomHistoryRepository(BaseRepository[SymptomHistory, Any, Any]):
    def __init__(self):
        super().__init__(SymptomHistory)

    def list_by_symptom_and_user(self, db: Session, symptom_id: str, user_id: str) -> List[SymptomHistory]:
        return (
            db.query(SymptomHistory)
            .filter(SymptomHistory.symptom_id == symptom_id, SymptomHistory.user_id == user_id)
            .order_by(SymptomHistory.created_at.desc())
            .all()
        )


body_region_repository = BodyRegionRepository()
symptom_repository = SymptomRepository()
symptom_history_repository = SymptomHistoryRepository()

