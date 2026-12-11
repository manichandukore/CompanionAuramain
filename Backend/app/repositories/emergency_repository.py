from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.emergency import EmergencyContact, SOSEvent
from app.repositories.base import BaseRepository


class EmergencyContactRepository(BaseRepository[EmergencyContact, Any, Any]):
    def __init__(self):
        super().__init__(EmergencyContact)

    def get_by_id_and_user(
        self, db: Session, contact_id: str, user_id: str
    ) -> Optional[EmergencyContact]:
        return (
            db.query(EmergencyContact)
            .filter(EmergencyContact.id == contact_id, EmergencyContact.user_id == user_id)
            .first()
        )

    def list_by_user(self, db: Session, user_id: str) -> List[EmergencyContact]:
        return (
            db.query(EmergencyContact)
            .filter(EmergencyContact.user_id == user_id)
            .order_by(EmergencyContact.is_primary.desc(), EmergencyContact.created_at.asc())
            .all()
        )

    def get_primary(self, db: Session, user_id: str) -> Optional[EmergencyContact]:
        return (
            db.query(EmergencyContact)
            .filter(EmergencyContact.user_id == user_id, EmergencyContact.is_primary == True)
            .first()
        )

    def unset_other_primaries(
        self, db: Session, user_id: str, exclude_contact_id: Optional[str] = None
    ) -> None:
        """Ensure only one emergency contact can be designated primary at any time."""
        query = db.query(EmergencyContact).filter(
            EmergencyContact.user_id == user_id,
            EmergencyContact.is_primary == True,
        )
        if exclude_contact_id:
            query = query.filter(EmergencyContact.id != exclude_contact_id)

        query.update({EmergencyContact.is_primary: False}, synchronize_session=False)

    def count_by_user(self, db: Session, user_id: str) -> int:
        return db.query(EmergencyContact).filter(EmergencyContact.user_id == user_id).count()


class SOSEventRepository(BaseRepository[SOSEvent, Any, Any]):
    def __init__(self):
        super().__init__(SOSEvent)

    def get_by_id_and_user(
        self, db: Session, event_id: str, user_id: str
    ) -> Optional[SOSEvent]:
        return (
            db.query(SOSEvent)
            .filter(SOSEvent.id == event_id, SOSEvent.user_id == user_id)
            .first()
        )

    def list_by_user(
        self,
        db: Session,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[SOSEvent]:
        query = db.query(SOSEvent).filter(SOSEvent.user_id == user_id)
        if status:
            query = query.filter(SOSEvent.status == status)
        return (
            query.order_by(SOSEvent.timestamp.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def resolve_event(
        self, db: Session, db_obj: SOSEvent, notes: Optional[str] = None
    ) -> SOSEvent:
        db_obj.status = "resolved"
        db_obj.resolved_at = datetime.now(timezone.utc)
        if notes:
            db_obj.notes = f"{db_obj.notes}\n[Resolution]: {notes}" if db_obj.notes else f"[Resolution]: {notes}"
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj


emergency_contact_repository = EmergencyContactRepository()
sos_event_repository = SOSEventRepository()

