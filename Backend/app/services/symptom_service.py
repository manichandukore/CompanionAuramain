from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.symptom import BodyRegion, Symptom, SymptomHistory
from app.repositories.symptom_repository import (
    body_region_repository,
    symptom_repository,
    symptom_history_repository,
)
from app.schemas.symptom import (
    BodyRegionResponse,
    SymptomCreateRequest,
    SymptomUpdateRequest,
    SymptomResponse,
    SymptomHistoryResponse,
)


class SymptomService:
    """
    Unified clinical symptom service for Senior Sathi.
    
    Supports:
    - Manual interactive Body Map submissions
    - Historical lifecycle tracking and symptom resolution
    - Future Aura-confirmed conversational symptom extractions
    
    Clinical Safety Rule:
    Never infer a medical diagnosis or emergency risk from pain severity alone.
    Pain severity is strictly self-reported elder input.
    """

    def get_body_regions(self, db: Session) -> List[BodyRegionResponse]:
        """Retrieve all registered anatomical body regions."""
        regions = body_region_repository.list_all(db)
        return [BodyRegionResponse.from_orm_model(r) for r in regions]

    def list_symptoms(
        self,
        db: Session,
        user_id: str,
        status_filter: Optional[str] = None,
        region_id: Optional[str] = None,
        source: Optional[str] = None,
    ) -> List[SymptomResponse]:
        """List symptoms for the authenticated elder with optional filters."""
        symptoms = symptom_repository.list_by_user(
            db, user_id=user_id, status=status_filter, region_id=region_id, source=source
        )
        return [SymptomResponse.from_orm_model(s) for s in symptoms]

    def get_symptom(self, db: Session, user_id: str, symptom_id: str) -> SymptomResponse:
        """Fetch a single symptom ensuring strict elder user isolation."""
        symptom = symptom_repository.get_by_id_and_user(db, symptom_id=symptom_id, user_id=user_id)
        if not symptom:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Symptom record not found or access denied.",
            )
        return SymptomResponse.from_orm_model(symptom)

    def record_symptom(
        self,
        db: Session,
        user_id: str,
        data: SymptomCreateRequest,
        source: Optional[str] = None,
        changed_by: str = "patient",
    ) -> SymptomResponse:
        """
        Record a new clinical symptom (via manual body map or Aura companion).
        
        Clinical Guardrail:
        Self-reported pain scores (0-10) are preserved without automated emergency
        triggering or artificial diagnostic inferences.
        """
        # Resolve body region metadata if not supplied
        region = body_region_repository.get_by_code(db, data.region_id)
        region_name = data.region_name or (region.name if region else data.region_id.title())
        anatomical_side = data.anatomical_side or (region.anatomical_side if region else "midline")
        symptom_name = data.symptom_name or f"{region_name} Discomfort"

        actual_source = source or data.source

        symptom = Symptom(
            user_id=user_id,
            region_id=data.region_id,
            region_name=region_name,
            anatomical_side=anatomical_side,
            symptom_name=symptom_name,
            pain_score=data.pain_score,
            pain_type=data.pain_type,
            onset_duration=data.onset_duration,
            frequency=data.frequency,
            status=data.status,
            aggravating_factors=data.aggravating_factors,
            relieving_factors=data.relieving_factors,
            notes=data.notes,
            source=actual_source,
            verified_by_patient=data.verified_by_patient,
            logged_at=datetime.now(timezone.utc),
            resolved_at=datetime.now(timezone.utc) if data.status == "resolved" else None,
        )
        db.add(symptom)
        db.flush()

        # Audit history initialization
        history = SymptomHistory(
            symptom_id=symptom.id,
            user_id=user_id,
            previous_status=None,
            new_status=symptom.status,
            pain_score=symptom.pain_score,
            notes=data.notes or f"Initial symptom logged ({actual_source})",
            changed_by=changed_by,
            created_at=datetime.now(timezone.utc),
        )
        db.add(history)
        db.commit()
        db.refresh(symptom)

        return SymptomResponse.from_orm_model(symptom)

    def update_symptom(
        self,
        db: Session,
        user_id: str,
        symptom_id: str,
        data: SymptomUpdateRequest,
        changed_by: str = "patient",
    ) -> SymptomResponse:
        """Update an existing symptom and record audit history if clinical status or pain shifts."""
        symptom = symptom_repository.get_by_id_and_user(db, symptom_id=symptom_id, user_id=user_id)
        if not symptom:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Symptom record not found or access denied.",
            )

        old_status = symptom.status
        old_pain = symptom.pain_score

        # Apply partial updates
        if data.symptom_name is not None:
            symptom.symptom_name = data.symptom_name
        if data.pain_score is not None:
            symptom.pain_score = data.pain_score
        if data.pain_type is not None:
            symptom.pain_type = data.pain_type
        if data.onset_duration is not None:
            symptom.onset_duration = data.onset_duration
        if data.frequency is not None:
            symptom.frequency = data.frequency
        if data.aggravating_factors is not None:
            symptom.aggravating_factors = data.aggravating_factors
        if data.relieving_factors is not None:
            symptom.relieving_factors = data.relieving_factors
        if data.notes is not None:
            symptom.notes = data.notes
        if data.verified_by_patient is not None:
            symptom.verified_by_patient = data.verified_by_patient

        status_changed = data.status is not None and data.status != old_status
        if status_changed:
            symptom.status = data.status
            if data.status == "resolved":
                symptom.resolved_at = datetime.now(timezone.utc)
            elif old_status == "resolved":
                symptom.resolved_at = None

        # Check if audit history should be appended
        pain_changed = data.pain_score is not None and data.pain_score != old_pain
        if status_changed or pain_changed or (data.notes is not None and data.notes != ""):
            now_ts = datetime.now(timezone.utc)
            latest_hist = (
                db.query(SymptomHistory)
                .filter(SymptomHistory.symptom_id == symptom.id)
                .order_by(SymptomHistory.created_at.desc())
                .first()
            )
            if latest_hist and latest_hist.created_at:
                last_dt = latest_hist.created_at
                if last_dt.tzinfo is None:
                    last_dt = last_dt.replace(tzinfo=timezone.utc)
                if now_ts <= last_dt:
                    now_ts = last_dt + timedelta(seconds=1)

            history = SymptomHistory(
                symptom_id=symptom.id,
                user_id=user_id,
                previous_status=old_status,
                new_status=symptom.status,
                pain_score=symptom.pain_score,
                notes=data.notes or f"Updated symptom: status={symptom.status}, pain={symptom.pain_score}",
                changed_by=changed_by,
                created_at=now_ts,
            )
            db.add(history)

        db.commit()
        db.refresh(symptom)
        return SymptomResponse.from_orm_model(symptom)

    def resolve_symptom(
        self,
        db: Session,
        user_id: str,
        symptom_id: str,
        notes: Optional[str] = None,
        changed_by: str = "patient",
    ) -> SymptomResponse:
        """Resolve an active symptom, setting resolved_at and logging historical transition."""
        symptom = symptom_repository.get_by_id_and_user(db, symptom_id=symptom_id, user_id=user_id)
        if not symptom:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Symptom record not found or access denied.",
            )

        old_status = symptom.status
        symptom.status = "resolved"
        symptom.resolved_at = datetime.now(timezone.utc)

        now_ts = datetime.now(timezone.utc)
        latest_hist = (
            db.query(SymptomHistory)
            .filter(SymptomHistory.symptom_id == symptom.id)
            .order_by(SymptomHistory.created_at.desc())
            .first()
        )
        if latest_hist and latest_hist.created_at:
            last_dt = latest_hist.created_at
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            if now_ts <= last_dt:
                now_ts = last_dt + timedelta(seconds=1)

        history = SymptomHistory(
            symptom_id=symptom.id,
            user_id=user_id,
            previous_status=old_status,
            new_status="resolved",
            pain_score=symptom.pain_score,
            notes=notes or "Symptom marked as resolved by patient.",
            changed_by=changed_by,
            created_at=now_ts,
        )
        db.add(history)
        db.commit()
        db.refresh(symptom)

        return SymptomResponse.from_orm_model(symptom)

    def delete_symptom(self, db: Session, user_id: str, symptom_id: str) -> None:
        """Delete a symptom record and associated history cascade."""
        symptom = symptom_repository.get_by_id_and_user(db, symptom_id=symptom_id, user_id=user_id)
        if not symptom:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Symptom record not found or access denied.",
            )
        db.delete(symptom)
        db.commit()

    def get_symptom_history(
        self, db: Session, user_id: str, symptom_id: str
    ) -> List[SymptomHistoryResponse]:
        """Fetch historical audit log for a symptom belonging to the authenticated user."""
        symptom = symptom_repository.get_by_id_and_user(db, symptom_id=symptom_id, user_id=user_id)
        if not symptom:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Symptom record not found or access denied.",
            )
        history = symptom_history_repository.list_by_symptom_and_user(db, symptom_id=symptom_id, user_id=user_id)
        return [SymptomHistoryResponse.from_orm_model(h) for h in history]


symptom_service = SymptomService()

