"""
Live Verification Script: Medical Report Management & OCR Processing.
Probes all report management, OCR parsing, security defense, and observation correction APIs.
"""
import io
import os
import sys
import json
import fitz  # PyMuPDF
from PIL import Image

# Prepend application root
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.core.database import SessionLocal, engine, Base
from app.core.seed import seed_development_data
from app.main import app

def print_section(title: str):
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)

def print_result(label: str, status_code: int, data: dict):
    print(f"\n[+] {label} -> HTTP {status_code}")
    print(json.dumps(data, indent=2))

def create_sample_digital_pdf() -> bytes:
    """Generate in-memory valid digital clinical lab report with PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "LAL PATHLABS - CLINICAL REFERENCE LABORATORY\n"
        "Patient: Demo User, Age: 68, Gender: Female\n"
        "Referring Doctor: Dr. Example\n"
        "Report Date: 2026-11-06\n\n"
        "TEST NAME                     RESULT   UNIT       REFERENCE INTERVAL\n"
        "--------------------------------------------------------------------\n"
        "Hemoglobin                    13.5     g/dL       12.0 - 15.0\n"
        "HbA1c (Glycated Hemoglobin)    7.1     %          4.0 - 5.6\n"
        "Fasting Blood Sugar           115      mg/dL      70 - 99\n"
        "Serum Creatinine              0.95     mg/dL      0.7 - 1.2\n"
        "Total Cholesterol             190      mg/dL      < 200\n"
    )
    page.insert_text(fitz.Point(50, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes

def run_verification():
    print_section("BATCH: MEDICAL REPORT MANAGEMENT & OCR PROCESSING VERIFICATION")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_development_data(db)

    with TestClient(app) as client:
        # 1. Authenticate Senior Patient (Demo User)
        print("\n--> Authenticating Demo User...")
        login_res = client.post(
            "/api/v1/auth/login",
            json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
        )
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        token = login_res.json()["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"    Authenticated successfully. Token: {token[:20]}...")

        # 2. Upload Digital PDF Report (POST /api/v1/reports)
        print_section("1. POST /api/v1/reports - Upload & OCR Extraction (Digital PDF)")
        pdf_bytes = create_sample_digital_pdf()
        files = {"file": ("demo_user_blood_report_nov2026.pdf", pdf_bytes, "application/pdf")}
        data = {
            "title": "Quarterly Diabetic & Lipid Panel",
            "category": "blood_test",
            "reportDate": "2026-11-06",
            "labName": "Dr. Lal PathLabs, Saket",
            "doctorName": "Dr. Example",
        }
        res_upload = client.post("/api/v1/reports", headers=headers, files=files, data=data)
        print_result("Uploaded Report", res_upload.status_code, res_upload.json())
        assert res_upload.status_code == 201
        report_data = res_upload.json()
        report_id = report_data["id"]
        assert len(report_data["extractedValues"]) == 5

        # 3. List Reports (GET /api/v1/reports)
        print_section("2. GET /api/v1/reports - List Medical Reports")
        res_list = client.get("/api/v1/reports", headers=headers)
        print_result("Reports List", res_list.status_code, res_list.json())
        assert res_list.status_code == 200
        assert len(res_list.json()) >= 1

        # 4. Get Report Detail (GET /api/v1/reports/{id})
        print_section("3. GET /api/v1/reports/{id} - Get Report Detail")
        res_get = client.get(f"/api/v1/reports/{report_id}", headers=headers)
        print_result("Single Report Detail", res_get.status_code, res_get.json())
        assert res_get.status_code == 200
        assert res_get.json()["id"] == report_id

        # 5. List Observations (GET /api/v1/reports/{id}/observations)
        print_section("4. GET /api/v1/reports/{id}/observations - List Extracted Observations")
        res_obs = client.get(f"/api/v1/reports/{report_id}/observations", headers=headers)
        print_result("Observations List", res_obs.status_code, res_obs.json())
        assert res_obs.status_code == 200
        observations = res_obs.json()
        assert len(observations) == 5
        target_obs = observations[0]
        obs_id = target_obs["id"]

        # 6. Correct Observation (PATCH /api/v1/reports/{id}/observations/{obs_id})
        print_section("5. PATCH /api/v1/reports/{id}/observations/{observation_id} - OCR Correction")
        patch_payload = {
            "metricValue": "13.6",
            "status": "normal",
            "unit": "g/dL",
            "referenceRange": "12.0 - 15.0",
        }
        res_corr = client.patch(
            f"/api/v1/reports/{report_id}/observations/{obs_id}",
            headers=headers,
            json=patch_payload,
        )
        print_result("Corrected Observation", res_corr.status_code, res_corr.json())
        assert res_corr.status_code == 200
        assert res_corr.json()["metricValue"] == "13.6"
        assert res_corr.json()["isCorrected"] is True

        # 7. View Report History Audit (GET /api/v1/reports/{id}/history)
        print_section("6. GET /api/v1/reports/{id}/history - Report & Correction Audit Trail")
        res_hist = client.get(f"/api/v1/reports/{report_id}/history", headers=headers)
        print_result("Report History", res_hist.status_code, res_hist.json())
        assert res_hist.status_code == 200
        history_events = res_hist.json()
        assert len(history_events) >= 2

        # 8. Update Report Metadata (PATCH /api/v1/reports/{id})
        print_section("7. PATCH /api/v1/reports/{id} - Update Report Metadata")
        res_meta = client.patch(
            f"/api/v1/reports/{report_id}",
            headers=headers,
            json={"title": "Updated: Semi-Annual Metabolic & Lipid Panel", "doctorName": "Dr. Example (Sr. Consultant)"},
        )
        print_result("Updated Metadata", res_meta.status_code, res_meta.json())
        assert res_meta.status_code == 200
        assert "Updated:" in res_meta.json()["title"]

        # 9. Verify Security Rejection (Malicious / Invalid File)
        print_section("8. POST /api/v1/reports - Security Defense: Reject Invalid / Spoofed File")
        fake_files = {"file": ("trojan_horse.pdf", b"NOT_A_REAL_PDF_HEADER", "application/pdf")}
        res_sec = client.post("/api/v1/reports", headers=headers, files=fake_files)
        print(f"[+] Rejected Spoofed PDF -> HTTP {res_sec.status_code} ({res_sec.json().get('detail')})")
        assert res_sec.status_code == 400

        # 10. Delete Report (DELETE /api/v1/reports/{id})
        print_section("9. DELETE /api/v1/reports/{id} - Delete Medical Report & Storage Cleanup")
        res_del = client.delete(f"/api/v1/reports/{report_id}", headers=headers)
        print(f"[+] Deleted Report -> HTTP {res_del.status_code}")
        assert res_del.status_code == 204

        # Subsequent GET should return 404
        res_get_deleted = client.get(f"/api/v1/reports/{report_id}", headers=headers)
        print(f"[+] Subsequent GET -> HTTP {res_get_deleted.status_code} (Properly de-listed)")
        assert res_get_deleted.status_code == 404

    print_section("ALL MEDICAL REPORT MANAGEMENT & OCR VERIFICATION STEPS PASSED!")

if __name__ == "__main__":
    run_verification()

