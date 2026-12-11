from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.report import (
    ObservationUpdateRequest,
    ReportHistoryResponse,
    ReportObservationResponse,
    ReportResponse,
    ReportUpdateRequest,
)
from app.schemas.chat import ReportExplanationResponse
from app.services.report_service import report_service
from app.services.chat_service import chat_service

router = APIRouter(tags=["Medical Reports & OCR"])


@router.post(
    "/reports",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload & Process Medical Report",
    description="Upload a medical lab report (PDF, JPG, PNG). Validates file signatures, runs PyMuPDF/OCR, extracts candidate test analytes without inventing values or ranges.",
)
@router.post(
    "/reports/upload",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def upload_report(
    request: Request,
    file: UploadFile = File(..., description="Medical report file (PDF, JPG, PNG up to 15MB)"),
    title: Optional[str] = Form(None, description="Optional custom title for the report"),
    category: str = Form("blood_test", description="Category: blood_test, imaging, prescription, discharge_summary, cardiac"),
    report_date: Optional[str] = Form(None, description="Clinical report date (YYYY-MM-DD)"),
    lab_name: Optional[str] = Form(None, description="Diagnostic laboratory name"),
    doctor_name: Optional[str] = Form(None, description="Referring clinician / doctor name"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = get_client_ip(request)
    return report_service.create_report(
        db=db,
        user_id=current_user.id,
        file=file,
        title=title,
        category=category,
        report_date=report_date,
        lab_name=lab_name,
        doctor_name=doctor_name,
        client_ip=client_ip,
    )


@router.get(
    "/reports",
    response_model=List[ReportResponse],
    summary="List Medical Reports",
    description="List all medical reports belonging to the authenticated elder.",
)
def list_reports(
    category: Optional[str] = Query(None, description="Filter by category (e.g. blood_test, imaging)"),
    extraction_status: Optional[str] = Query(None, description="Filter by status (completed, manual_review_needed)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return report_service.list_reports(
        db=db,
        user_id=current_user.id,
        category=category,
        extraction_status=extraction_status,
    )


@router.get(
    "/reports/{id}",
    response_model=ReportResponse,
    summary="Get Medical Report Detail",
    description="Retrieve a specific medical report and its extracted observations by ID.",
)
def get_report(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return report_service.get_report(db=db, user_id=current_user.id, report_id=id)


@router.patch(
    "/reports/{id}",
    response_model=ReportResponse,
    summary="Update Report Metadata",
    description="Update metadata for a medical report (title, category, date, lab name, doctor name).",
)
def update_report(
    id: str,
    payload: ReportUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = get_client_ip(request)
    return report_service.update_report(
        db=db, user_id=current_user.id, report_id=id, data=payload, client_ip=client_ip
    )


@router.delete(
    "/reports/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete Medical Report",
    description="Delete a medical report, cascading observation records and safely removing stored disk files.",
)
def delete_report(
    id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = get_client_ip(request)
    report_service.delete_report(
        db=db, user_id=current_user.id, report_id=id, client_ip=client_ip
    )
    return None


@router.get(
    "/reports/{id}/observations",
    response_model=List[ReportObservationResponse],
    summary="List Report Observations",
    description="Retrieve all candidate and verified observations extracted from the specified report.",
)
def get_report_observations(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return report_service.get_observations(db=db, user_id=current_user.id, report_id=id)


@router.patch(
    "/reports/{id}/observations/{observation_id}",
    response_model=ReportObservationResponse,
    summary="Correct Candidate Observation",
    description="Clinician or elder manual OCR correction for an extracted observation. Automatically logs history audit.",
)
def correct_observation(
    id: str,
    observation_id: str,
    payload: ObservationUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client_ip = get_client_ip(request)
    return report_service.update_observation(
        db=db,
        user_id=current_user.id,
        report_id=id,
        observation_id=observation_id,
        data=payload,
        client_ip=client_ip,
    )


@router.get(
    "/reports/{id}/history",
    response_model=List[ReportHistoryResponse],
    summary="Get Report Audit History",
    description="Retrieve audit history of file uploads, metadata edits, and OCR corrections.",
)
def get_report_history(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return report_service.get_report_history(db=db, user_id=current_user.id, report_id=id)


@router.post(
    "/reports/{id}/explain",
    response_model=ReportExplanationResponse,
    summary="Aura Report Explanation",
    description="Analyzes medical lab report observations, producing plain-language eldercare guidance without inventing diagnoses or treatments.",
)
def explain_report(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return chat_service.explain_report(db=db, report_id=id, user_id=current_user.id)


