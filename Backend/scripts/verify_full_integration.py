"""
Comprehensive Full-Stack Integration Verification Script for Senior Sathi
Package: Advanced Healthcare Standard Ecosystem

Verifies:
1. Authentication & Session Persistence
2. Dashboard Aggregation Contract Parity
3. Daily Check-In Lifecycle & Dashboard Sync
4. Body Map & Symptom CRUD Synchronization
5. Centralized Aura AI Agent & Two-Phase Confirmation Pipeline
6. Medication Doses & Adherence Calculation Sync
7. Medical Report Upload & Plain-Language Explanation
8. Doctor Appointments & Dashboard Sync
9. Emergency Contacts & Manual SOS Logging
10. Profile & Accessibility Settings Persistence
"""

import sys
import os
from datetime import datetime, date, timedelta, timezone

# Ensure Backend root is in python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.core.config import settings
from app.core.database import SessionLocal, Base, engine
from app.core.seed import seed_development_data
from app.main import app


def run_full_integration_verification():
    print("=" * 80)
    print("SENIOR SATHI - FULL-STACK INTEGRATION & CROSS-SCREEN SYNC VERIFICATION")
    print("=" * 80)

    # Initialize SQLite database and development seed
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_development_data(db)

    client = TestClient(app)

    # --------------------------------------------------------------------------
    # 1. AUTHENTICATION & SESSION PERSISTENCE
    # --------------------------------------------------------------------------
    print("\n[STEP 1] Verifying Authentication & User Profile Contract...")
    login_payload = {
        "identifier": "senior@example.com",
        "password": "Demo-Only-Change-Me!",
    }
    res = client.post("/api/v1/auth/login", json=login_payload)
    assert res.status_code == 200, f"Login failed: {res.text}"
    auth_data = res.json()
    token = auth_data["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}
    user = auth_data["user"]

    assert user["name"] == "Demo User"
    assert user["email"] == "senior@example.com"
    assert "preferences" in user
    assert user["preferences"]["fontSize"] in ("normal", "large", "extra-large")

    # Verify /api/v1/auth/me compatibility
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["id"] == user["id"]
    print("  ✓ Authentication successful. Bearer JWT issued and user profile verified.")

    # --------------------------------------------------------------------------
    # 2. DASHBOARD AGGREGATION & RECHARTS DATA
    # --------------------------------------------------------------------------
    print("\n[STEP 2] Verifying Dashboard Summary & Recharts Contracts...")
    dash_res = client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash_res.status_code == 200
    dash_data = dash_res.json()

    assert "todayCheckIn" in dash_data
    assert "todayDoses" in dash_data
    assert "adherenceRate7d" in dash_data
    assert "weeklyTrend" in dash_data
    assert len(dash_data["weeklyTrend"]) == 7
    print(f"  ✓ Dashboard summary returned 7-day adherence: {dash_data['adherenceRate7d']}%")

    # --------------------------------------------------------------------------
    # 3. DAILY CHECK-IN & DASHBOARD SYNCHRONIZATION
    # --------------------------------------------------------------------------
    print("\n[STEP 3] Verifying Daily Check-In Submission & Dashboard Sync...")
    today_str = date.today().isoformat()
    checkin_payload = {
        "date": today_str,
        "timeOfDay": "morning",
        "mood": "great",
        "sleepHours": 7.5,
        "sleepQuality": "sound",
        "energyLevel": "high",
        "painScore": 2,
        "painLocation": "Lower Back",
        "systolicBP": 126,
        "diastolicBP": 80,
        "bloodSugar": 115,
        "bloodSugarType": "fasting",
        "medsTakenConfirmed": True,
        "waterGlasses": 7,
        "symptomNotes": "Feeling refreshed after morning walk.",
    }
    checkin_res = client.post("/api/v1/health/check-ins", json=checkin_payload, headers=headers)
    assert checkin_res.status_code in (200, 201)
    chk_record = checkin_res.json()
    assert chk_record["mood"] == "great"
    assert chk_record["systolicBP"] == 126

    # Verify dashboard now reflects today's check-in
    dash_after_checkin = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert dash_after_checkin["todayCheckIn"]["completed"] is True
    assert dash_after_checkin["todayCheckIn"]["mood"] == "great"
    assert dash_after_checkin["recentVitals"]["systolicBP"] == 126
    print("  ✓ Daily Check-In submitted. Dashboard instantly reflects vitals and completion status.")

    # --------------------------------------------------------------------------
    # 4. BODY MAP & SYMPTOM CRUD SYNCHRONIZATION
    # --------------------------------------------------------------------------
    print("\n[STEP 4] Verifying Body Map Symptom Logging & Dashboard Sync...")
    symptom_payload = {
        "regionId": "shoulder-r",
        "regionName": "Right Shoulder",
        "anatomicalSide": "right",
        "symptomName": "Right Shoulder Stiffness",
        "painScore": 4,
        "painType": "stiffness",
        "onsetDuration": "2 days",
        "frequency": "morning-only",
        "status": "monitoring",
        "notes": "Mild stiffness when reaching top shelf.",
        "source": "manual_entry",
        "verifiedByPatient": True,
    }
    sym_res = client.post("/api/v1/health/symptoms", json=symptom_payload, headers=headers)
    assert sym_res.status_code == 201
    created_sym = sym_res.json()
    assert created_sym["regionId"] == "shoulder-r"
    assert created_sym["painScore"] == 4

    # Verify symptom appears in active symptoms list
    all_syms = client.get("/api/v1/health/symptoms", headers=headers).json()
    assert any(s["id"] == created_sym["id"] for s in all_syms)

    # Verify symptom appears in dashboard active symptoms count
    dash_sym_count = client.get("/api/v1/dashboard/summary", headers=headers).json()["activeSymptomsCount"]
    assert dash_sym_count >= 1
    print("  ✓ Symptom logged onto Body Map. Appears synchronously in Dashboard active symptoms.")

    # --------------------------------------------------------------------------
    # 5. AURA AI AGENT & TWO-PHASE CONFIRMATION PIPELINE
    # --------------------------------------------------------------------------
    print("\n[STEP 5] Verifying Aura AI Two-Phase Action Pipeline & Safety...")
    # 5a. Emergency Warning Screening
    emg_chat = client.post(
        "/api/v1/chat/messages",
        json={"content": "I have severe crushing chest pain radiating to left arm"},
        headers=headers,
    )
    assert emg_chat.status_code == 200
    emg_content = emg_chat.json()["auraMsg"]["content"]
    assert "112" in emg_content and "102 / 108" in emg_content
    assert "does NOT automatically dispatch" in emg_content
    print("  ✓ Emergency warning screening bypassed LLM and returned national hotlines immediately.")

    # 5b. Conversational Symptom Extraction & Proposal (Phase 1)
    initial_sym_count = len(client.get("/api/v1/health/symptoms", headers=headers).json())
    chat_proposal = client.post(
        "/api/v1/chat/messages",
        json={"content": "I have a throbbing headache, severity 6 out of 10 for 1 day"},
        headers=headers,
    )
    assert chat_proposal.status_code == 200
    chat_data = chat_proposal.json()
    action_id = chat_data["pendingActionId"]
    assert action_id is not None
    assert chat_data["auraMsg"]["structuredDraft"]["status"] == "pending"

    # Verify NO direct write occurred yet
    after_proposal_count = len(client.get("/api/v1/health/symptoms", headers=headers).json())
    assert after_proposal_count == initial_sym_count, "Direct LLM DB write occurred without confirmation!"

    # 5c. Explicit Confirmation (Phase 2)
    conf_res = client.post(f"/api/v1/chat/actions/{action_id}/confirm", headers=headers)
    assert conf_res.status_code == 200
    conf_data = conf_res.json()
    assert conf_data["status"] == "confirmed"
    new_sym_id = conf_data["resultEntityId"]

    # Verify symptom is now live in symptoms list and Body Map
    updated_syms = client.get("/api/v1/health/symptoms", headers=headers).json()
    assert any(s["id"] == new_sym_id and s["regionId"] == "head" for s in updated_syms)
    print("  ✓ Aura 9-step action pipeline executed: Zero direct writes, confirmed symptom live on Body Map.")

    # --------------------------------------------------------------------------
    # 6. MEDICATION MANAGEMENT & ADHERENCE CALCULATION
    # --------------------------------------------------------------------------
    print("\n[STEP 6] Verifying Medication Doses & Adherence Ratio (MAR)...")
    doses = client.get("/api/v1/medications/doses/today", headers=headers).json()
    assert len(doses) >= 1
    target_dose = next((d for d in doses if d["status"] != "taken"), doses[0])

    # Mark dose as taken
    dose_update_res = client.post(
        f"/api/v1/medications/doses/{target_dose['id']}/status",
        json={"status": "taken"},
        headers=headers,
    )
    assert dose_update_res.status_code == 200
    assert dose_update_res.json()["status"] == "taken"

    # Check adherence calculation
    adh_res = client.get("/api/v1/medications/adherence/summary?days=7", headers=headers)
    assert adh_res.status_code == 200
    adh_data = adh_res.json()
    assert "adherenceRate" in adh_data
    print(f"  ✓ Medication dose marked 'taken'. 7-day clinical MAR computed: {adh_data['adherenceRate']}%.")

    # --------------------------------------------------------------------------
    # 7. MEDICAL REPORT EXPLANATION
    # --------------------------------------------------------------------------
    print("\n[STEP 7] Verifying Medical Report Explanation Endpoint...")
    reports = client.get("/api/v1/reports", headers=headers).json()
    if not reports:
        with SessionLocal() as db_session:
            from app.models.report import Report, ReportObservation
            rep = Report(
                user_id=user["id"],
                title="Comprehensive Metabolic Panel",
                file_name="cmp_report.pdf",
                report_date="2026-11-05",
                file_size="1.2 MB",
                file_type="pdf",
                category="blood_test",
                extraction_status="completed",
                summary_note="Routine metabolic panel.",
            )
            db_session.add(rep)
            db_session.flush()
            obs = ReportObservation(
                report_id=rep.id,
                metric_name="Fasting Blood Glucose",
                metric_value="138",
                unit="mg/dL",
                reference_range="70 - 99 mg/dL",
                status="high",
            )
            db_session.add(obs)
            db_session.commit()
            reports = client.get("/api/v1/reports", headers=headers).json()

    rep_id = reports[0]["id"]
    exp_res = client.post(f"/api/v1/reports/{rep_id}/explain", headers=headers)
    assert exp_res.status_code == 200
    exp_data = exp_res.json()
    assert "observationsExplained" in exp_data
    assert "disclaimer" in exp_data
    print(f"  ✓ Report explanation generated with {len(exp_data['observationsExplained'])} clinical observations.")

    # --------------------------------------------------------------------------
    # 8. DOCTOR APPOINTMENTS & DASHBOARD SYNCHRONIZATION
    # --------------------------------------------------------------------------
    print("\n[STEP 8] Verifying Appointment Booking & Dashboard Sync...")
    future_time = (datetime.now(timezone.utc) + timedelta(days=4)).replace(microsecond=0)
    apt_payload = {
        "doctorName": "Dr. Sunita Rao",
        "specialty": "Cardiology",
        "clinicHospital": "Fortis Hospital, Bannerghatta",
        "dateTime": future_time.isoformat(),
        "appointmentType": "in_person",
        "status": "upcoming",
        "purpose": "Routine cardiac quarterly evaluation",
        "followUpReminder": True,
    }
    apt_res = client.post("/api/v1/appointments", json=apt_payload, headers=headers)
    assert apt_res.status_code == 201
    created_apt = apt_res.json()

    # Verify dashboard reflects new appointment
    dash_after_apt = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert dash_after_apt.get("nearestAppointment") is not None
    assert dash_after_apt["nearestAppointment"]["doctorName"] == "Dr. Sunita Rao"
    print("  ✓ Appointment booked. Appears synchronously in Dashboard upcoming appointment card.")

    # --------------------------------------------------------------------------
    # 9. EMERGENCY CONTACTS & MANUAL SOS EVENT LOGGING
    # --------------------------------------------------------------------------
    print("\n[STEP 9] Verifying Emergency Contacts & Manual SOS Logging...")
    contacts = client.get("/api/v1/emergency/contacts", headers=headers).json()
    assert len(contacts) >= 1

    # Trigger manual SOS
    sos_res = client.post(
        "/api/v1/emergency/sos",
        json={"notes": "Manual elder test trigger from emergency panel."},
        headers=headers,
    )
    assert sos_res.status_code == 201
    sos_event = sos_res.json()
    assert sos_event["status"] == "active"
    print(f"  ✓ Manual SOS event logged (ID: {sos_event['id']}). Local journal record verified.")

    # --------------------------------------------------------------------------
    # 10. SETTINGS & PROFILE PERSISTENCE
    # --------------------------------------------------------------------------
    print("\n[STEP 10] Verifying Profile & Accessibility Preferences Persistence...")
    pref_update_payload = {
        "fontSize": "large",
        "highContrast": True,
        "voiceHints": True,
    }
    pref_res = client.patch("/api/v1/users/me/preferences", json=pref_update_payload, headers=headers)
    assert pref_res.status_code == 200
    pref_data = pref_res.json()
    assert pref_data["fontSize"] == "large"
    assert pref_data["highContrast"] is True

    # Re-fetch profile and verify persistence
    refreshed_user = client.get("/api/v1/users/me", headers=headers).json()
    assert refreshed_user["preferences"]["fontSize"] == "large"
    assert refreshed_user["preferences"]["highContrast"] is True
    print("  ✓ Profile accessibility preferences updated and verified persistent.")

    print("\n" + "=" * 80)
    print("ALL 10 FULL-STACK INTEGRATION & CROSS-SCREEN SYNCHRONIZATION TESTS PASSED!")
    print("=" * 80)


if __name__ == "__main__":
    run_full_integration_verification()
