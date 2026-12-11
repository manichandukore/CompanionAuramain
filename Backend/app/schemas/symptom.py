from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import Field, model_validator
from app.schemas.base import CamelModel


class BodyRegionResponse(CamelModel):
    id: str
    region_code: str
    name: str
    anatomical_side: Literal["left", "right", "midline", "bilateral"]
    view: Literal["anterior", "posterior", "both"]
    svg_path_id: Optional[str] = None
    pin_coordinates: Optional[Dict[str, float]] = None

    @classmethod
    def from_orm_model(cls, region: Any) -> "BodyRegionResponse":
        pin = None
        if region.pin_x is not None and region.pin_y is not None:
            pin = {"x": float(region.pin_x), "y": float(region.pin_y)}

        return cls(
            id=region.id or region.region_code,
            region_code=region.region_code,
            name=region.name,
            anatomical_side=region.anatomical_side,
            view=region.view_orientation,
            svg_path_id=region.svg_path_id,
            pin_coordinates=pin,
        )


class SymptomBase(CamelModel):
    region_id: str
    region_name: Optional[str] = None
    anatomical_side: Optional[Literal["left", "right", "midline", "bilateral"]] = None
    symptom_name: Optional[str] = None
    pain_score: int = Field(..., ge=0, le=10, description="Self-reported pain score from 0 (none) to 10 (maximum)")
    pain_type: Literal["throbbing", "sharp", "dull-ache", "burning", "stiffness", "tingling"] = "dull-ache"
    onset_duration: str = Field(..., min_length=1, max_length=64, description="E.g. '3 days', '2 weeks'")
    frequency: Literal["constant", "intermittent", "on-movement", "morning-only"] = "on-movement"
    status: Literal["monitoring", "attention", "resolved"] = "monitoring"
    aggravating_factors: Optional[str] = None
    relieving_factors: Optional[str] = None
    notes: Optional[str] = None
    source: Literal["manual_entry", "aura_chat", "check_in"] = "manual_entry"
    verified_by_patient: bool = True


class SymptomCreateRequest(SymptomBase):
    pass


class SymptomUpdateRequest(CamelModel):
    symptom_name: Optional[str] = None
    pain_score: Optional[int] = Field(None, ge=0, le=10)
    pain_type: Optional[Literal["throbbing", "sharp", "dull-ache", "burning", "stiffness", "tingling"]] = None
    onset_duration: Optional[str] = None
    frequency: Optional[Literal["constant", "intermittent", "on-movement", "morning-only"]] = None
    status: Optional[Literal["monitoring", "attention", "resolved"]] = None
    aggravating_factors: Optional[str] = None
    relieving_factors: Optional[str] = None
    notes: Optional[str] = None
    verified_by_patient: Optional[bool] = None


class SymptomResolveRequest(CamelModel):
    notes: Optional[str] = None


class SymptomResponse(CamelModel):
    id: str
    region_id: str
    region_name: str
    anatomical_side: Optional[str] = None
    symptom_name: str
    pain_score: int
    pain_type: str
    onset_duration: str
    frequency: str
    status: str
    aggravating_factors: Optional[str] = None
    relieving_factors: Optional[str] = None
    notes: Optional[str] = None
    source: str
    verified_by_patient: bool
    logged_at: str
    resolved_at: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_orm_model(cls, sym: Any) -> "SymptomResponse":
        return cls(
            id=sym.id,
            region_id=sym.region_id,
            region_name=sym.region_name,
            anatomical_side=sym.anatomical_side,
            symptom_name=sym.symptom_name,
            pain_score=sym.pain_score,
            pain_type=sym.pain_type,
            onset_duration=sym.onset_duration,
            frequency=sym.frequency,
            status=sym.status,
            aggravating_factors=sym.aggravating_factors,
            relieving_factors=sym.relieving_factors,
            notes=sym.notes,
            source=sym.source,
            verified_by_patient=sym.verified_by_patient,
            logged_at=sym.logged_at.isoformat() if sym.logged_at else datetime.utcnow().isoformat(),
            resolved_at=sym.resolved_at.isoformat() if sym.resolved_at else None,
            created_at=sym.created_at.isoformat() if hasattr(sym, "created_at") and sym.created_at else None,
            updated_at=sym.updated_at.isoformat() if hasattr(sym, "updated_at") and sym.updated_at else None,
        )


class SymptomHistoryResponse(CamelModel):
    id: str
    symptom_id: str
    previous_status: Optional[str] = None
    new_status: str
    pain_score: int
    notes: Optional[str] = None
    changed_by: str
    created_at: str

    @classmethod
    def from_orm_model(cls, hist: Any) -> "SymptomHistoryResponse":
        return cls(
            id=hist.id,
            symptom_id=hist.symptom_id,
            previous_status=hist.previous_status,
            new_status=hist.new_status,
            pain_score=hist.pain_score,
            notes=hist.notes,
            changed_by=hist.changed_by,
            created_at=hist.created_at.isoformat() if hist.created_at else datetime.utcnow().isoformat(),
        )

