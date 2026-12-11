from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.report import Report, ReportObservation, ReportHistory
from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository[Report, Any, Any]):
    def __init__(self):
        super().__init__(Report)

    def get_by_id_and_user(self, db: Session, report_id: str, user_id: str) -> Optional[Report]:
        return (
            db.query(Report)
            .filter(Report.id == report_id, Report.user_id == user_id)
            .first()
        )

    def list_by_user(
        self,
        db: Session,
        user_id: str,
        category: Optional[str] = None,
        extraction_status: Optional[str] = None,
    ) -> List[Report]:
        query = db.query(Report).filter(Report.user_id == user_id)
        if category:
            query = query.filter(Report.category == category)
        if extraction_status:
            query = query.filter(Report.extraction_status == extraction_status)
        return query.order_by(Report.uploaded_at.desc()).all()


class ReportObservationRepository(BaseRepository[ReportObservation, Any, Any]):
    def __init__(self):
        super().__init__(ReportObservation)

    def get_by_id_and_report(
        self, db: Session, observation_id: str, report_id: str
    ) -> Optional[ReportObservation]:
        return (
            db.query(ReportObservation)
            .filter(ReportObservation.id == observation_id, ReportObservation.report_id == report_id)
            .first()
        )

    def list_by_report(self, db: Session, report_id: str) -> List[ReportObservation]:
        return (
            db.query(ReportObservation)
            .filter(ReportObservation.report_id == report_id)
            .order_by(ReportObservation.created_at.asc())
            .all()
        )


class ReportHistoryRepository(BaseRepository[ReportHistory, Any, Any]):
    def __init__(self):
        super().__init__(ReportHistory)

    def log(
        self,
        db: Session,
        *,
        report_id: str,
        user_id: str,
        action: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> ReportHistory:
        hist = ReportHistory(
            report_id=report_id,
            user_id=user_id,
            action=action,
            details=details or {},
        )
        db.add(hist)
        db.flush()
        return hist

    def list_by_report(self, db: Session, report_id: str) -> List[ReportHistory]:
        return (
            db.query(ReportHistory)
            .filter(ReportHistory.report_id == report_id)
            .order_by(ReportHistory.created_at.desc())
            .all()
        )


report_repository = ReportRepository()
report_observation_repository = ReportObservationRepository()
report_history_repository = ReportHistoryRepository()

