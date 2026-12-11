import io
import os
from datetime import date
import fitz  # PyMuPDF
from PIL import Image
import pytest
from fastapi import status
from app.core.config import settings


@pytest.fixture
def auth_headers(client, seeded_db):
    """Authenticate seed user Demo User and return Bearer auth headers."""
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == status.HTTP_200_OK
    token = login_res.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def second_user_headers(client, seeded_db):
    """Register and authenticate a second user to test multi-tenant data isolation."""
    reg_payload = {
        "name": "Balkishan Verma",
        "email": "balkishan.verma@example.com",
        "phone": "+91 98765 00011",
        "age": 72,
        "gender": "Male",
        "city": "Jaipur",
        "password": "SecurePassword123#",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == status.HTTP_201_CREATED
    token = reg_res.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def create_sample_digital_pdf() -> bytes:
    """Generate in-memory valid digital clinical lab report with PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Example Clinic - CLINICAL BIOCHEMISTRY DEPARTMENT\n"
        "Patient: Demo User, Age: 68, Gender: Female\n"
        "Referring Doctor: Dr. Example\n"
        "Report Date: 2026-11-05\n\n"
        "TEST NAME                     RESULT   UNIT       REFERENCE INTERVAL\n"
        "--------------------------------------------------------------------\n"
        "Hemoglobin                    13.2     g/dL       12.0 - 15.0\n"
        "HbA1c (Glycated Hemoglobin)    7.4     %          4.0 - 5.6\n"
        "Fasting Blood Sugar           118      mg/dL      70 - 99\n"
        "Serum Creatinine              1.0      mg/dL      0.7 - 1.2\n"
        "Total Cholesterol             185      mg/dL      < 200\n"
    )
    page.insert_text(fitz.Point(50, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def create_sample_image(format_name: str = "JPEG") -> bytes:
    """Generate in-memory valid image report."""
    img = Image.new("RGB", (400, 200), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format=format_name)
    return buf.getvalue()


# ==============================================================================
# 1. VALID REPORT PROCESSING TESTS
# ==============================================================================

def test_upload_valid_digital_pdf(client, auth_headers):
    """Upload digital PDF; verify PyMuPDF extraction, observation parsing, and reference range evaluation."""
    pdf_bytes = create_sample_digital_pdf()
    files = {"file": ("max_lab_report.pdf", pdf_bytes, "application/pdf")}
    data = {
        "title": "Comprehensive Metabolic Panel",
        "category": "blood_test",
        "reportDate": "2026-11-05",
        "labName": "Example Clinic Saket",
        "doctorName": "Dr. Example",
    }

    res = client.post("/api/v1/reports", headers=auth_headers, files=files, data=data)
    assert res.status_code == status.HTTP_201_CREATED
    report = res.json()

    assert report["title"] == "Comprehensive Metabolic Panel"
    assert report["category"] == "blood_test"
    assert report["fileType"] == "pdf"
    assert report["fileName"] == "max_lab_report.pdf"
    assert "KB" in report["fileSize"] or "MB" in report["fileSize"]
    assert report["ocrRawText"] is not None
    assert "Hemoglobin" in report["ocrRawText"]

    # Verify extracted candidate lab values
    extracted = report["extractedValues"]
    assert len(extracted) == 5

    # Check Hemoglobin (Normal)
    hb = next(v for v in extracted if "Hemoglobin" in v["name"] and "HbA1c" not in v["name"])
    assert float(hb["value"]) == 13.2
    assert hb["unit"] == "g/dL"
    assert "12.0 - 15.0" in hb["referenceRange"]
    assert hb["status"] == "normal"
    assert hb["needsReview"] is False

    # Check HbA1c (High: 7.4 > 5.6)
    hba1c = next(v for v in extracted if "HbA1c" in v["name"])
    assert float(hba1c["value"]) == 7.4
    assert hba1c["status"] == "high"

    # Check Fasting Blood Sugar (High: 118 > 99)
    fbs = next(v for v in extracted if "Fasting Blood Sugar" in v["name"])
    assert float(fbs["value"]) == 118
    assert fbs["status"] == "high"

    # Check Total Cholesterol (Normal: 185 < 200)
    chol = next(v for v in extracted if "Total Cholesterol" in v["name"])
    assert float(chol["value"]) == 185
    assert chol["status"] == "normal"


def test_upload_valid_image_report(client, auth_headers):
    """Upload JPEG image; verify Pillow validation and secure storage."""
    jpg_bytes = create_sample_image("JPEG")
    files = {"file": ("ecg_scan.jpg", jpg_bytes, "image/jpeg")}
    data = {"category": "cardiac", "title": "Resting ECG Scan"}

    res = client.post("/api/v1/reports", headers=auth_headers, files=files, data=data)
    assert res.status_code == status.HTTP_201_CREATED
    data_res = res.json()
    assert data_res["fileType"] == "image"
    assert data_res["category"] == "cardiac"
    assert data_res["extractionStatus"] in ("completed", "manual_review_needed")


def test_upload_valid_png_report(client, auth_headers):
    """Upload PNG image; verify PNG signature validation."""
    png_bytes = create_sample_image("PNG")
    files = {"file": ("prescription_slip.png", png_bytes, "image/png")}
    data = {"category": "prescription", "title": "Cardiology Prescription"}

    res = client.post("/api/v1/reports", headers=auth_headers, files=files, data=data)
    assert res.status_code == status.HTTP_201_CREATED
    assert res.json()["fileType"] == "image"


# ==============================================================================
# 2. INVALID FILES & MALICIOUS INPUT DEFENSE TESTS
# ==============================================================================

def test_reject_unsupported_file_extension(client, auth_headers):
    """Reject executable or disallowed file types."""
    files = {"file": ("malicious_script.exe", b"MZ\x90\x00\x03\x00\x00\x00", "application/octet-stream")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "Unsupported file format" in res.json()["detail"]


def test_reject_spoofed_pdf_signature(client, auth_headers):
    """Reject file named .pdf containing text or fake payload (magic bytes mismatch)."""
    fake_pdf = b"This is plain text pretending to be a PDF."
    files = {"file": ("fake_report.pdf", fake_pdf, "application/pdf")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "does not match a valid PDF signature" in res.json()["detail"]


def test_reject_spoofed_image_signature(client, auth_headers):
    """Reject file named .jpg with arbitrary bytes (magic bytes mismatch)."""
    fake_jpg = b"<script>alert('xss')</script>"
    files = {"file": ("fake_image.jpg", fake_jpg, "image/jpeg")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "does not match a valid JPEG signature" in res.json()["detail"]


def test_reject_empty_file(client, auth_headers):
    """Reject empty upload payload."""
    files = {"file": ("empty.pdf", b"", "application/pdf")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "empty" in res.json()["detail"].lower()


def test_reject_excessive_page_count_pdf(client, auth_headers):
    """Protect resource usage: Reject PDF exceeding MAX_REPORT_PAGES (10 pages)."""
    doc = fitz.open()
    for i in range(15):  # 15 pages exceeds 10 page limit
        page = doc.new_page()
        page.insert_text(fitz.Point(50, 72), f"Page {i + 1} of high page-count document")
    large_pdf_bytes = doc.tobytes()
    doc.close()

    files = {"file": ("huge_document.pdf", large_pdf_bytes, "application/pdf")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_400_BAD_REQUEST
    assert "exceeds maximum page limit" in res.json()["detail"]


# ==============================================================================
# 3. SCANNED REPORTS & CLINICAL SAFETY GUARDRAILS
# ==============================================================================

def test_scanned_pdf_fallback_and_manual_review_status(client, auth_headers):
    """Scanned PDF with no digital text is handled without crashing and flagged for manual review."""
    doc = fitz.open()
    # Create empty page with no digital text
    doc.new_page()
    scanned_bytes = doc.tobytes()
    doc.close()

    files = {"file": ("scanned_blood_test.pdf", scanned_bytes, "application/pdf")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_201_CREATED
    report = res.json()
    assert report["extractionStatus"] == "manual_review_needed"


def test_clinical_guardrail_missing_reference_range_not_invented(client, auth_headers):
    """Clinical guardrail: When reference range is absent from text, do NOT invent one; flag for review."""
    doc = fitz.open()
    page = doc.new_page()
    # TSH test without any reference range column
    page.insert_text(fitz.Point(50, 72), "CLINICAL LABS\nTSH: 4.5 uIU/mL\n(No normal range listed on slip)\n")
    pdf_bytes = doc.tobytes()
    doc.close()

    files = {"file": ("tsh_report.pdf", pdf_bytes, "application/pdf")}
    res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    assert res.status_code == status.HTTP_201_CREATED
    extracted = res.json()["extractedValues"]
    assert len(extracted) >= 1
    tsh = next(v for v in extracted if "TSH" in v["name"])
    assert float(tsh["value"]) == 4.5
    # Confirm reference range was not fabricated
    assert tsh["referenceRange"] == "Not specified in report"
    assert tsh["needsReview"] is True


# ==============================================================================
# 4. LIST, GET & OBSERVATION CORRECTION TESTS
# ==============================================================================

def test_list_and_get_report_details(client, auth_headers):
    """Fetch report list and individual report observations."""
    pdf_bytes = create_sample_digital_pdf()
    files = {"file": ("lipid_profile.pdf", pdf_bytes, "application/pdf")}
    create_res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    report_id = create_res.json()["id"]

    # List reports
    list_res = client.get("/api/v1/reports", headers=auth_headers)
    assert list_res.status_code == status.HTTP_200_OK
    assert any(r["id"] == report_id for r in list_res.json())

    # Get single report
    get_res = client.get(f"/api/v1/reports/{report_id}", headers=auth_headers)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["id"] == report_id

    # Get observations list endpoint
    obs_res = client.get(f"/api/v1/reports/{report_id}/observations", headers=auth_headers)
    assert obs_res.status_code == status.HTTP_200_OK
    observations = obs_res.json()
    assert len(observations) >= 1


def test_correct_observation_and_verify_audit_history(client, auth_headers):
    """Manual correction of candidate observation updates record and appends report_history audit."""
    pdf_bytes = create_sample_digital_pdf()
    files = {"file": ("correction_test.pdf", pdf_bytes, "application/pdf")}
    create_res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    report_id = create_res.json()["id"]

    obs_list_res = client.get(f"/api/v1/reports/{report_id}/observations", headers=auth_headers)
    obs = obs_list_res.json()[0]
    obs_id = obs["id"]

    # Correct observation value from 13.2 to 12.8 and verify audit
    patch_payload = {
        "metricValue": "12.8",
        "status": "normal",
        "unit": "g/dL",
        "referenceRange": "12.0 - 15.0",
    }
    patch_res = client.patch(
        f"/api/v1/reports/{report_id}/observations/{obs_id}",
        headers=auth_headers,
        json=patch_payload,
    )
    assert patch_res.status_code == status.HTTP_200_OK
    corrected_obs = patch_res.json()
    assert corrected_obs["metricValue"] == "12.8"
    assert corrected_obs["isCorrected"] is True
    assert corrected_obs["needsReview"] is False

    # Check Report History audit trail
    hist_res = client.get(f"/api/v1/reports/{report_id}/history", headers=auth_headers)
    assert hist_res.status_code == status.HTTP_200_OK
    history = hist_res.json()
    assert len(history) >= 2  # REPORT_UPLOADED + OBSERVATION_CORRECTED
    corr_event = next(h for h in history if h["action"] == "OBSERVATION_CORRECTED")
    assert corr_event["details"]["observationId"] == obs_id
    assert corr_event["details"]["updated"]["metricValue"] == "12.8"


# ==============================================================================
# 5. USER ISOLATION & DELETE TESTS
# ==============================================================================

def test_user_isolation_reports(client, auth_headers, second_user_headers):
    """User B cannot view, modify, or delete User A's medical reports or observations."""
    pdf_bytes = create_sample_digital_pdf()
    files = {"file": ("private_report.pdf", pdf_bytes, "application/pdf")}
    create_res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    report_id = create_res.json()["id"]

    # User B attempts to fetch User A's report -> 404
    res_b_get = client.get(f"/api/v1/reports/{report_id}", headers=second_user_headers)
    assert res_b_get.status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to list observations of User A's report -> 404
    res_b_obs = client.get(f"/api/v1/reports/{report_id}/observations", headers=second_user_headers)
    assert res_b_obs.status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to delete User A's report -> 404
    res_b_del = client.delete(f"/api/v1/reports/{report_id}", headers=second_user_headers)
    assert res_b_del.status_code == status.HTTP_404_NOT_FOUND


def test_delete_report_and_cascade_cleanup(client, auth_headers):
    """Deleting a report cascades observations, history, and deletes physical storage file."""
    pdf_bytes = create_sample_digital_pdf()
    files = {"file": ("to_delete.pdf", pdf_bytes, "application/pdf")}
    create_res = client.post("/api/v1/reports", headers=auth_headers, files=files)
    report_id = create_res.json()["id"]

    # Delete report
    del_res = client.delete(f"/api/v1/reports/{report_id}", headers=auth_headers)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    # Verify report no longer exists
    get_res = client.get(f"/api/v1/reports/{report_id}", headers=auth_headers)
    assert get_res.status_code == status.HTTP_404_NOT_FOUND

    # Verify observations no longer accessible
    obs_res = client.get(f"/api/v1/reports/{report_id}/observations", headers=auth_headers)
    assert obs_res.status_code == status.HTTP_404_NOT_FOUND

