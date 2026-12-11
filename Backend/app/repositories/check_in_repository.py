from typing import Any, List, Optional
from sqlalchemy.orm import Session
from app.models.check_in import CheckIn
from app.repositories.base import BaseRepository


class CheckInRepository(BaseRepository[CheckIn, Any, Any]):
    def __init__(self):
        super().__init__(CheckIn)

    def get_by_id_and_user(self, db: Session, checkin_id: str, user_id: str) -> Optional[CheckIn]:
        return (
            db.query(CheckIn)
            .filter(CheckIn.id == checkin_id, CheckIn.user_id == user_id)
            .first()
        )

    def get_by_user_date_slot(
        self, db: Session, user_id: str, checkin_date: str, time_of_day: str
    ) -> Optional[CheckIn]:
        return (
            db.query(CheckIn)
            .filter(
                CheckIn.user_id == user_id,
                CheckIn.checkin_date == checkin_date,
                CheckIn.time_of_day == time_of_day,
            )
            .first()
        )

    def list_by_user(
        self,
        db: Session,
        user_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[CheckIn]:
        query = db.query(CheckIn).filter(CheckIn.user_id == user_id)
        if start_date:
            query = query.filter(CheckIn.checkin_date >= start_date)
        if end_date:
            query = query.filter(CheckIn.checkin_date <= end_date)
        return query.order_by(CheckIn.checkin_date.desc(), CheckIn.time_of_day.asc()).offset(offset).limit(limit).all()


check_in_repository = CheckInRepository()

