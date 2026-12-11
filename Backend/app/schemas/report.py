from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import Field, field_validator
from app.schemas.base import CamelModel


class ExtractedLabValue(CamelModel):
    name: str = Field(..., description="Standardized clinical analyte / test name")
    value: Union[float, str] = Field(..., description="Extracted numerical or qualitative test result")
    unit: str = Field(default="", description="Measurement unit (e.g., mg/dL, g/dL, %)")
    reference_range: str = Field(default="", description="Laboratory normal reference interval")
    status: Literal["normal", "high", "low", "critical"] = Field(
        default="normal", description="Evaluated clinical status relative to reference range"
    )
    confidence_score: float = Field(
        default=1.0, ge=0.0, le=1.0, description="OCR and parser extraction confidence level"
    )
    needs_review: bool = Field(
        default=False, description="Flagged for manual verification if confidence is low or range missing"
    )
    is_corrected: bool = Field(
        default=False, description="Indicates whether this candidate value was modified by the elder or clinician"
    )


class ObservationUpdateRequest(CamelModel):
    metric_name: Optional[str] = Field(None, min_length=1, max_length=128)
    metric_value: Optional[str] = Field(None, min_length=1, max_length=64)
    unit: Optional[str] = Field(None, max_length=32)
    reference_range: Optional[str] = Field(None, max_length=64)
    status: Optional[Literal["normal", "high", "low", "critical"]] = None

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ("normal", "high", "low", "critical"):
            raise ValueError("status must be one of: 'normal', 'high', 'low', 'critical'")
        return v


class ReportObservationResponse(CamelModel):
    id: str
    report_id: str
    metric_name: str
    metric_value: str
    unit: str
    reference_range: str
    status: Literal["normal", "high", "low", "critical"]
    confidence_score: float
    needs_review: bool
    is_corrected: bool
    created_at: str

    @classmethod
    def from_orm_model(cls, obs: Any) -> "ReportObservationResponse":
        return cls(
            id=obs.id,
            report_id=obs.report_id,
            metric_name=obs.metric_name,
            metric_value=obs.metric_value,
            unit=obs.unit or "",
            reference_range=obs.reference_range or "",
            status=obs.status,
            confidence_score=obs.confidence_score or 1.0,
            needs_review=getattr(obs, "needs_review", False),
            is_corrected=getattr(obs, "is_corrected", False),
            created_at=obs.created_at.isoformat() if isinstance(obs.created_at, datetime) else str(obs.created_at),
        )


class ReportHistoryResponse(CamelModel):
    id: str
    report_id: str
    action: str
    details: Optional[Dict[str, Any]] = None
    created_at: str

    @classmethod
    def from_orm_model(cls, hist: Any) -> "ReportHistoryResponse":
        return cls(
            id=hist.id,
            report_id=hist.report_id,
            action=hist.action,
            details=hist.details or {},
            created_at=hist.created_at.isoformat() if isinstance(hist.created_at, datetime) else str(hist.created_at),
        )


class ReportUpdateRequest(CamelModel):
    title: Optional[str] = Field(None, min_length=2, max_length=180)
    category: Optional[Literal["blood_test", "imaging", "prescription", "discharge_summary", "cardiac"]] = None
    date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    lab_name: Optional[str] = Field(None, max_length=180)
    doctor_name: Optional[str] = Field(None, max_length=128)
    summary_note: Optional[str] = None


class ReportResponse(CamelModel):
    id: str
    title: str
    category: Literal["blood_test", "imaging", "prescription", "discharge_summary", "cardiac"]
    date: str
    lab_name: Optional[str] = None
    doctor_name: Optional[str] = None
    file_url: Optional[str] = None
    file_name: str
    file_size: str
    file_type: Literal["pdf", "image"]
    extraction_status: Literal["processing", "completed", "manual_review_needed", "failed"]
    extracted_values: List[ExtractedLabValue] = Field(default_factory=list)
    summary_note: Optional[str] = None
    ocr_raw_text: Optional[str] = None
    uploaded_at: str
    observations: Optional[List[ReportObservationResponse]] = None
    history: Optional[List[ReportHistoryResponse]] = None

    @classmethod
    def from_orm_model(cls, report: Any, include_observations: bool = True) -> "ReportResponse":
        obs_list = getattr(report, "observations", []) or []
        extracted = []
        obs_responses = []
        for o in obs_list:
            # Try parsing numeric value for frontend compatibility
            val_raw = o.metric_value
            try:
                val: Union[float, str] = float(val_raw) if "." in val_raw else int(val_raw)
            except ValueError:
                val = val_raw

            extracted.append(
                ExtractedLabValue(
                    name=o.metric_name,
                    value=val,
                    unit=o.unit or "",
                    reference_range=o.reference_range or "",
                    status=o.status,
                    confidence_score=o.confidence_score or 1.0,
                    needs_review=getattr(o, "needs_review", False),
                    is_corrected=getattr(o, "is_corrected", False),
                )
            )
            obs_responses.append(ReportObservationResponse.from_orm_model(o))

        hist_responses = []
        for h in (getattr(report, "history", []) or []):
            hist_responses.append(ReportHistoryResponse.from_orm_model(h))

        return cls(
            id=report.id,
            title=report.title,
            category=report.category,
            date=report.report_date,
            lab_name=report.lab_name,
            doctor_name=report.doctor_name,
            file_url=report.file_url,
            file_name=report.file_name,
            file_size=report.file_size,
            file_type=report.file_type,
            extraction_status=report.extraction_status,
            extracted_values=extracted,
            summary_note=report.summary_note,
            ocr_raw_text=report.ocr_raw_text,
            uploaded_at=report.uploaded_at.isoformat() if isinstance(report.uploaded_at, datetime) else str(report.uploaded_at),
            observations=obs_responses if include_observations else None,
            history=hist_responses if hist_responses else None,
        )

