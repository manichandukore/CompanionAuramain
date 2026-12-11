import logging
import os
import re
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.base import generate_uuid
from app.models.report import Report, ReportObservation
from app.repositories.audit_repository import audit_repository
from app.repositories.report_repository import (
    report_history_repository,
    report_observation_repository,
    report_repository,
)
from app.schemas.report import (
    ObservationUpdateRequest,
    ReportHistoryResponse,
    ReportObservationResponse,
    ReportResponse,
    ReportUpdateRequest,
)
from app.services.ocr_service import ocr_service

logger = logging.getLogger(__name__)


class ReportService:
    """
    Core service for managing private medical documents, OCR text extraction,
    and clinical observation lifecycle.
    """

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """Strip insecure path traversals, null bytes, and non-alphanumeric chars."""
        base = os.path.basename(filename)
        clean = re.sub(r"[^\w\.-]", "_", base)
        return clean or "document"

    def create_report(
        self,
        db: Session,
        *,
        user_id: str,
        file: UploadFile,
        title: Optional[str] = None,
        category: str = "blood_test",
        report_date: Optional[str] = None,
        lab_name: Optional[str] = None,
        doctor_name: Optional[str] = None,
        client_ip: Optional[str] = None,
    ) -> ReportResponse:
        """
        Upload, validate, securely store, and extract medical lab document.
        Protects against malicious files, excessive page counts, and resource exhaustion.
        """
        # Read file contents into memory
        file_bytes = file.file.read()
        file_size_bytes = len(file_bytes)

        # 1. Strict security validation (magic bytes, extension, size limit)
        file_type = ocr_service.validate_file_security(
            file.filename or "unknown", file_bytes, file.content_type
        )

        # 2. Private, user-scoped storage directory
        user_upload_dir = os.path.join(settings.UPLOAD_DIR, user_id)
        os.makedirs(user_upload_dir, exist_ok=True)

        safe_filename = self._sanitize_filename(file.filename or "unnamed_document")
        file_uuid = generate_uuid()
        stored_filename = f"{file_uuid}_{safe_filename}"
        stored_filepath = os.path.join(user_upload_dir, stored_filename)

        with open(stored_filepath, "wb") as f:
            f.write(file_bytes)

        file_url = f"/api/v1/reports/files/{file_uuid}/{safe_filename}"

        # 3. Format human-readable file size string
        if file_size_bytes >= 1024 * 1024:
            size_str = f"{file_size_bytes / (1024 * 1024):.1f} MB"
        else:
            size_str = f"{max(file_size_bytes // 1024, 1)} KB"

        # 4. Extract document text via PyMuPDF or Tesseract/Pillow
        if file_type == "pdf":
            raw_text, is_scanned = ocr_service.extract_text_from_pdf(file_bytes)
        else:
            raw_text = ocr_service.extract_text_from_image(file_bytes)
            is_scanned = True

        # 5. Extract candidate laboratory observations (never invent missing values or ranges)
        obs_data, summary_note = ocr_service.parse_candidate_observations(raw_text)

        # 6. Extraction status evaluation
        if not obs_data:
            extraction_status = "manual_review_needed"
        elif any(o.get("needs_review") for o in obs_data):
            extraction_status = "manual_review_needed"
        else:
            extraction_status = "completed"

        # 7. Establish clean title and date
        default_title = (
            title
            or os.path.splitext(safe_filename)[0].replace("-", " ").replace("_", " ").title()
        )
        effective_date = report_date or date.today().isoformat()

        # 8. Create Report model
        report = Report(
            user_id=user_id,
            title=default_title,
            category=category,
            report_date=effective_date,
            lab_name=lab_name,
            doctor_name=doctor_name,
            file_url=file_url,
            file_name=file.filename or safe_filename,
            file_size=size_str,
            file_type=file_type,
            extraction_status=extraction_status,
            summary_note=summary_note,
            ocr_raw_text=raw_text,
            uploaded_at=datetime.now(timezone.utc),
        )
        db.add(report)
        db.flush()

        # 9. Create Observation records
        for od in obs_data:
            obs = ReportObservation(
                report_id=report.id,
                metric_name=od["metric_name"],
                metric_value=str(od["metric_value"]),
                unit=od["unit"],
                reference_range=od["reference_range"],
                status=od["status"],
                confidence_score=od["confidence_score"],
                needs_review=od["needs_review"],
                is_corrected=False,
                created_at=datetime.now(timezone.utc),
            )
            db.add(obs)

        # 10. Audit History & System Log
        report_history_repository.log(
            db,
            report_id=report.id,
            user_id=user_id,
            action="REPORT_UPLOADED",
            details={
                "fileName": file.filename,
                "fileSize": size_str,
                "fileType": file_type,
                "isScanned": is_scanned,
                "extractedObservationsCount": len(obs_data),
            },
        )
        audit_repository.log(
            db,
            action="REPORT_UPLOADED",
            entity_type="REPORT",
            entity_id=report.id,
            user_id=user_id,
            ip_address=client_ip,
            details={"title": report.title, "observationsCount": len(obs_data)},
        )

        db.commit()
        db.refresh(report)

        return ReportResponse.from_orm_model(report)

    def list_reports(
        self,
        db: Session,
        user_id: str,
        category: Optional[str] = None,
        extraction_status: Optional[str] = None,
    ) -> List[ReportResponse]:
        """Fetch all reports belonging to the authenticated elder."""
        reports = report_repository.list_by_user(
            db, user_id=user_id, category=category, extraction_status=extraction_status
        )
        return [ReportResponse.from_orm_model(r) for r in reports]

    def get_report(self, db: Session, user_id: str, report_id: str) -> ReportResponse:
        """Fetch single report with multi-tenant ownership check."""
        report = report_repository.get_by_id_and_user(db, report_id=report_id, user_id=user_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical report not found or access denied.",
            )
        return ReportResponse.from_orm_model(report)

    def get_observations(
        self, db: Session, user_id: str, report_id: str
    ) -> List[ReportObservationResponse]:
        """Fetch candidate and verified observations for a report."""
        report = report_repository.get_by_id_and_user(db, report_id=report_id, user_id=user_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical report not found or access denied.",
            )
        observations = report_observation_repository.list_by_report(db, report_id=report.id)
        return [ReportObservationResponse.from_orm_model(o) for o in observations]

    def update_observation(
        self,
        db: Session,
        user_id: str,
        report_id: str,
        observation_id: str,
        data: ObservationUpdateRequest,
        client_ip: Optional[str] = None,
    ) -> ReportObservationResponse:
        """
        Elder or clinician OCR correction for a candidate observation.
        Maintains audit history with before-and-after values.
        """
        report = report_repository.get_by_id_and_user(db, report_id=report_id, user_id=user_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical report not found or access denied.",
            )

        obs = report_observation_repository.get_by_id_and_report(
            db, observation_id=observation_id, report_id=report.id
        )
        if not obs:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Laboratory observation not found in this report.",
            )

        previous_state = {
            "metricName": obs.metric_name,
            "metricValue": obs.metric_value,
            "unit": obs.unit,
            "referenceRange": obs.reference_range,
            "status": obs.status,
        }

        # Apply updates
        if data.metric_name is not None:
            obs.metric_name = data.metric_name
        if data.metric_value is not None:
            obs.metric_value = data.metric_value
        if data.unit is not None:
            obs.unit = data.unit
        if data.reference_range is not None:
            obs.reference_range = data.reference_range
        if data.status is not None:
            obs.status = data.status

        obs.is_corrected = True
        obs.needs_review = False  # Explicit correction resolves review flag

        updated_state = {
            "metricName": obs.metric_name,
            "metricValue": obs.metric_value,
            "unit": obs.unit,
            "referenceRange": obs.reference_range,
            "status": obs.status,
        }

        # Record correction in report history
        report_history_repository.log(
            db,
            report_id=report.id,
            user_id=user_id,
            action="OBSERVATION_CORRECTED",
            details={
                "observationId": obs.id,
                "previous": previous_state,
                "updated": updated_state,
            },
        )
        audit_repository.log(
            db,
            action="REPORT_OBSERVATION_CORRECTED",
            entity_type="REPORT_OBSERVATION",
            entity_id=obs.id,
            user_id=user_id,
            ip_address=client_ip,
            details={"reportId": report.id, "previous": previous_state, "updated": updated_state},
        )

        db.commit()
        db.refresh(obs)
        return ReportObservationResponse.from_orm_model(obs)

    def update_report(
        self,
        db: Session,
        user_id: str,
        report_id: str,
        data: ReportUpdateRequest,
        client_ip: Optional[str] = None,
    ) -> ReportResponse:
        """Update report metadata (title, category, doctor, lab)."""
        report = report_repository.get_by_id_and_user(db, report_id=report_id, user_id=user_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical report not found or access denied.",
            )

        if data.title is not None:
            report.title = data.title
        if data.category is not None:
            report.category = data.category
        if data.date is not None:
            report.report_date = data.date
        if data.lab_name is not None:
            report.lab_name = data.lab_name
        if data.doctor_name is not None:
            report.doctor_name = data.doctor_name
        if data.summary_note is not None:
            report.summary_note = data.summary_note

        report_history_repository.log(
            db,
            report_id=report.id,
            user_id=user_id,
            action="REPORT_METADATA_UPDATED",
            details={"updatedFields": list(data.model_dump(exclude_unset=True).keys())},
        )

        db.commit()
        db.refresh(report)
        return ReportResponse.from_orm_model(report)

    def delete_report(
        self, db: Session, user_id: str, report_id: str, client_ip: Optional[str] = None
    ) -> None:
        """
        Delete a medical report, cascading observations, history, and deleting disk file.
        """
        report = report_repository.get_by_id_and_user(db, report_id=report_id, user_id=user_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical report not found or access denied.",
            )

        # Securely remove disk file if stored
        user_upload_dir = os.path.join(settings.UPLOAD_DIR, user_id)
        if report.file_url:
            # File URL format: /api/v1/reports/files/{file_uuid}/{safe_filename}
            parts = report.file_url.split("/")
            if len(parts) >= 2:
                file_uuid = parts[-2]
                safe_name = parts[-1]
                disk_path = os.path.join(user_upload_dir, f"{file_uuid}_{safe_name}")
                if os.path.exists(disk_path):
                    try:
                        os.remove(disk_path)
                    except Exception as e:
                        logger.warning("Could not delete physical report file %s: %s", disk_path, str(e))

        # Log deletion in system audit log before removing DB record
        audit_repository.log(
            db,
            action="REPORT_DELETED",
            entity_type="REPORT",
            entity_id=report.id,
            user_id=user_id,
            ip_address=client_ip,
            details={"title": report.title, "fileName": report.file_name},
        )

        db.delete(report)
        db.commit()

    def get_report_history(
        self, db: Session, user_id: str, report_id: str
    ) -> List[ReportHistoryResponse]:
        """Fetch audit log for report creations and corrections."""
        report = report_repository.get_by_id_and_user(db, report_id=report_id, user_id=user_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medical report not found or access denied.",
            )
        history = report_history_repository.list_by_report(db, report_id=report.id)
        return [ReportHistoryResponse.from_orm_model(h) for h in history]


report_service = ReportService()

