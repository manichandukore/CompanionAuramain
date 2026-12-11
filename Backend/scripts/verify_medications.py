"""
Batch 4 Live Verification Script: Medication Management & In-App Reminders.
Probes all Batch 4 endpoints against live application context with realistic elder health scenarios.
"""
import sys
import os
import json
from datetime import date, timedelta

# Prepend application root
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.core.config import settings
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

def run_verification():
    print_section("BATCH 4 LIVE VERIFICATION: MEDICATION MANAGEMENT & IN-APP REMINDERS")

    # 1. Ensure DB and seed data
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_development_data(db)

    with TestClient(app) as client:
        # 2. Authenticate Senior Patient (Demo User)
        print("\n--> Authenticating Demo User...")
        login_res = client.post(
            "/api/v1/auth/login",
            json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
        )
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        token = login_res.json()["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"    Authenticated successfully. Token: {token[:20]}...")

        # 3. Create New Medication (Metformin 500mg, twice daily)
        print_section("1. POST /api/v1/medications - Create Prescription")
        create_payload = {
            "name": "Metformin 500mg",
            "dosage": "1 tablet (500mg)",
            "form": "tablet",
            "frequency": "twice_daily",
            "instructions": "after_meal",
            "purpose": "Type-2 diabetes glycemic regulation",
            "prescribedBy": "Dr. Example",
            "startDate": date.today().isoformat(),
            "currentStock": 30,
            "refillThreshold": 8,
            "colorTag": "#10B981",
            "notes": "Take morning and evening after meals with water.",
            "customScheduleTimes": ["08:30", "20:30"],
        }
        res_create = client.post("/api/v1/medications", headers=headers, json=create_payload)
        print_result("Created Medication", res_create.status_code, res_create.json())
        assert res_create.status_code == 201
        med_id = res_create.json()["id"]

        # 4. List Medications with Refill Estimates
        print_section("2. GET /api/v1/medications - List Prescriptions & Refill Estimates")
        res_list = client.get("/api/v1/medications", headers=headers)
        print_result("Medications List", res_list.status_code, res_list.json())
        assert res_list.status_code == 200
        assert len(res_list.json()) >= 2  # Seeded Telmisartan + Metformin

        # 5. Fetch Single Medication Detail
        print_section("3. GET /api/v1/medications/{id} - Get Prescription Detail")
        res_get = client.get(f"/api/v1/medications/{med_id}", headers=headers)
        print_result("Single Medication", res_get.status_code, res_get.json())
        assert res_get.status_code == 200

        # 6. Patch Medication (Update Stock & Instructions)
        print_section("4. PATCH /api/v1/medications/{id} - Update Prescription & Stock")
        patch_payload = {
            "currentStock": 10,
            "notes": "Updated note: Doctor advised taking with low glycemic breakfast.",
        }
        res_patch = client.patch(f"/api/v1/medications/{med_id}", headers=headers, json=patch_payload)
        print_result("Patched Medication", res_patch.status_code, res_patch.json())
        assert res_patch.status_code == 200
        assert res_patch.json()["currentStock"] == 10

        # 7. Get Medication Doses for Today
        print_section("5. GET /api/v1/medication-doses - Today's Generated Dose Occurrences")
        today_str = date.today().isoformat()
        res_doses = client.get(f"/api/v1/medication-doses?date={today_str}", headers=headers)
        print_result("Today's Doses", res_doses.status_code, res_doses.json())
        assert res_doses.status_code == 200
        doses = res_doses.json()
        assert len(doses) >= 1
        target_dose = next(d for d in doses if d["medicationId"] == med_id)
        first_dose_id = target_dose["id"]

        # 8. Mark Dose as 'taken' (Inventory Stock Decrement)
        print_section("6. PATCH /api/v1/medication-doses/{id} - Record Dose Status ('taken')")
        dose_payload_taken = {
            "status": "taken",
            "notes": "Taken on time with glass of lukewarm water.",
        }
        res_dose_taken = client.patch(f"/api/v1/medication-doses/{first_dose_id}", headers=headers, json=dose_payload_taken)
        print_result("Dose Taken", res_dose_taken.status_code, res_dose_taken.json())
        assert res_dose_taken.status_code == 200
        assert res_dose_taken.json()["status"] == "taken"

        # Verify stock was decremented from 10 to 9
        res_med_stock_check = client.get(f"/api/v1/medications/{med_id}", headers=headers)
        print(f"    Stock after dose 'taken': {res_med_stock_check.json()['currentStock']} (expected 9)")
        assert res_med_stock_check.json()["currentStock"] == 9

        # 9. Switch Dose to 'skipped' (Inventory Stock Restored)
        print_section("7. PATCH /api/v1/medication-doses/{id} - Change Status ('skipped')")
        dose_payload_skipped = {
            "status": "skipped",
            "notes": "Fasting for morning clinical blood test; skipped upon doctor's advice.",
        }
        res_dose_skipped = client.patch(f"/api/v1/medication-doses/{first_dose_id}", headers=headers, json=dose_payload_skipped)
        print_result("Dose Skipped", res_dose_skipped.status_code, res_dose_skipped.json())
        assert res_dose_skipped.status_code == 200
        assert res_dose_skipped.json()["status"] == "skipped"

        # Verify stock was restored from 9 to 10
        res_med_stock_restored = client.get(f"/api/v1/medications/{med_id}", headers=headers)
        print(f"    Stock after status reverted to 'skipped': {res_med_stock_restored.json()['currentStock']} (expected 10)")
        assert res_med_stock_restored.json()["currentStock"] == 10

        # 10. Clinical Adherence Summary (MAR Formula)
        print_section("8. GET /api/v1/medications/adherence/summary - Medication Adherence Ratio (MAR)")
        res_adh = client.get("/api/v1/medications/adherence/summary?days=30", headers=headers)
        print_result("Adherence Summary", res_adh.status_code, res_adh.json())
        assert res_adh.status_code == 200
        assert "adherenceRate" in res_adh.json()
        assert "formula" in res_adh.json()

        # 11. Create In-App Reminder
        print_section("9. POST /api/v1/reminders - Create In-App Reminder")
        rem_payload = {
            "title": "Evening Metformin Dose",
            "message": "Time for your post-dinner Metformin 500mg tablet with water.",
            "category": "medication",
            "scheduledTime": "20:30",
            "daysOfWeek": [0, 1, 2, 3, 4, 5, 6],
            "metadata": {"medicationId": med_id},
        }
        res_rem = client.post("/api/v1/reminders", headers=headers, json=rem_payload)
        print_result("Created Reminder", res_rem.status_code, res_rem.json())
        assert res_rem.status_code == 201
        rem_id = res_rem.json()["id"]

        # 12. List In-App Reminders
        print_section("10. GET /api/v1/reminders - List Active Reminders")
        res_rem_list = client.get("/api/v1/reminders", headers=headers)
        print_result("Reminders List", res_rem_list.status_code, res_rem_list.json())
        assert res_rem_list.status_code == 200
        assert len(res_rem_list.json()) >= 1

        # 13. Trigger Due Reminder Check & List In-App Notifications
        print_section("11. GET /api/v1/notifications - In-App Notification Feed")
        from app.services.reminder_service import reminder_service
        from datetime import datetime
        from zoneinfo import ZoneInfo
        with SessionLocal() as db_session:
            # Trigger check for 20:30
            fixed_now = datetime(2026, 11, 7, 20, 30, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
            reminder_service._check_and_trigger_due_reminders(db=db_session, now_override=fixed_now)

        res_notif = client.get("/api/v1/notifications", headers=headers)
        print_result("Notifications List", res_notif.status_code, res_notif.json())
        assert res_notif.status_code == 200
        notifs = res_notif.json()
        assert len(notifs) >= 1
        notif_id = notifs[0]["id"]

        # 14. Mark Notification as Read
        print_section("12. PATCH /api/v1/notifications/{id} - Mark Notification As Read")
        res_read = client.patch(f"/api/v1/notifications/{notif_id}", headers=headers, json={"isRead": True})
        print_result("Notification Marked Read", res_read.status_code, res_read.json())
        assert res_read.status_code == 200
        assert res_read.json()["isRead"] is True

        # 15. Delete Medication
        print_section("13. DELETE /api/v1/medications/{id} - Remove Prescription")
        res_del = client.delete(f"/api/v1/medications/{med_id}", headers=headers)
        print(f"[+] Deleted Medication -> HTTP {res_del.status_code}")
        assert res_del.status_code == 204

        # Confirm 404 after deletion
        res_get_del = client.get(f"/api/v1/medications/{med_id}", headers=headers)
        print(f"[+] Subsequent GET -> HTTP {res_get_del.status_code} (Properly de-listed)")
        assert res_get_del.status_code == 404

    print_section("ALL 13 BATCH 4 VERIFICATION STEPS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_verification()
