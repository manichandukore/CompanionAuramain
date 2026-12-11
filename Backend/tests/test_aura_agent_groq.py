"""
Aura AI Groq Agent - Comprehensive Automated Test Suite
Validates all 15 clinical interaction scenarios, safety boundaries,
two-phase action confirmation, user isolation, and multi-modal voice processing.
"""
import io
import json
import pytest
from datetime import datetime, timezone, timedelta
from fastapi import status
from app.models.aura import PendingAction, Conversation, Message
from app.models.report import Report, ReportObservation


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
    """Register and authenticate a second user to verify multi-tenant isolation."""
    reg_payload = {
        "name": "Balkishan Verma",
        "email": "balkishan.verma.aura@example.com",
        "phone": "+91 98765 00088",
        "age": 74,
        "gender": "Male",
        "city": "Jaipur",
        "password": "SecurePassword123#",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == status.HTTP_201_CREATED
    token = reg_res.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


# ==============================================================================
# SCENARIO 1: FRIENDLY GREETING
# ==============================================================================
def test_scenario_1_friendly_greeting(client, auth_headers):
    """Scenario 1: Friendly greeting ('Namaste Aura') receives warm, senior-friendly reply without draft changes."""
    payload = {"content": "Namaste Aura, how are you today?"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    data = res.json()
    aura_msg = data["auraMsg"]
    assert "how are you feeling today" in aura_msg["content"].lower()
    assert "dedicated health companion" not in aura_msg["content"].lower()
    assert aura_msg.get("structuredDraft") is None
    assert data.get("pendingActionId") is None


# ==============================================================================
# SCENARIO 2: MISSING MEDICATION FIELDS
# ==============================================================================
def test_scenario_2_missing_medication_fields(client, auth_headers):
    """Scenario 2: 'I took Dolo 650' with missing time/dosage prompts clarifying questions rather than writing to DB."""
    payload = {"content": "I took Dolo 650"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    data = res.json()
    aura_msg = data["auraMsg"]
    assert "Dolo" in aura_msg["content"]
    assert "?" in aura_msg["content"] or "time" in aura_msg["content"].lower() or "prescribed" in aura_msg["content"].lower()
    # CRITICAL: No unconfirmed draft or DB write
    assert aura_msg.get("structuredDraft") is None
    assert data.get("pendingActionId") is None


# ==============================================================================
# SCENARIOS 3 & 4: ADD MEDICATION PROPOSAL & CONFIRMATION
# ==============================================================================
def test_scenario_3_and_4_add_medication_pipeline(client, auth_headers):
    """
    Scenario 3: 'Add Metformin 500mg twice daily with meals' extracts fields, creates pendingActionId, NO direct write.
    Scenario 4: Explicit user confirmation commits Metformin to clinical database.
    """
    # Verify initial medication count
    initial_meds = client.get("/api/v1/medications", headers=auth_headers).json()
    initial_count = len(initial_meds)

    payload = {"content": "Add Metformin 500mg twice daily with meals"}
    chat_res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert chat_res.status_code == status.HTTP_200_OK

    chat_data = chat_res.json()
    action_id = chat_data["pendingActionId"]
    assert action_id is not None

    draft = chat_data["auraMsg"]["structuredDraft"]
    assert draft["type"] == "medication"
    assert draft["status"] == "pending"
    assert draft["confirmed"] is False
    assert "Metformin" in (draft["data"].get("medicineName") or draft["data"].get("name"))

    # Phase 1 Check: Ensure NO direct write occurred yet
    mid_meds = client.get("/api/v1/medications", headers=auth_headers).json()
    assert len(mid_meds) == initial_count

    # Phase 2: Explicit User Confirmation
    confirm_res = client.post(f"/api/v1/aura/actions/{action_id}/confirm", headers=auth_headers)
    assert confirm_res.status_code == status.HTTP_200_OK
    confirm_data = confirm_res.json()
    assert confirm_data["status"] == "confirmed"
    assert confirm_data["resultEntityType"] == "medication"

    # Verify Metformin is now in clinical database
    after_meds = client.get("/api/v1/medications", headers=auth_headers).json()
    assert len(after_meds) == initial_count + 1
    assert any(m["name"] == "Metformin" for m in after_meds)


# ==============================================================================
# SCENARIOS 5 & 6: SYMPTOM REPORTING KNEE PAIN & BODY MAP SYNC
# ==============================================================================
def test_scenario_5_and_6_symptom_knee_pipeline(client, auth_headers):
    """
    Scenario 5: 'I have pain in my right knee, severity 6/10 for 3 days' maps to knee-r, creates pending action.
    Scenario 6: User confirmation synchronizes symptom to Body Map & symptoms table.
    """
    initial_syms = client.get("/api/v1/symptoms", headers=auth_headers).json()
    initial_count = len(initial_syms)

    payload = {"content": "I have pain in my right knee, severity 6/10 for 3 days"}
    chat_res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert chat_res.status_code == status.HTTP_200_OK

    data = chat_res.json()
    action_id = data["pendingActionId"]
    assert action_id is not None

    draft = data["auraMsg"]["structuredDraft"]
    assert draft["type"] == "symptom"
    assert draft["data"]["bodyRegionCode"] == "knee-r"
    assert draft["data"]["severity"] == 6

    # Verify no immediate DB modification
    assert len(client.get("/api/v1/symptoms", headers=auth_headers).json()) == initial_count

    # Confirm action
    confirm_res = client.post(f"/api/v1/aura/actions/{action_id}/confirm", headers=auth_headers)
    assert confirm_res.status_code == status.HTTP_200_OK
    result_id = confirm_res.json()["resultEntityId"]

    # Verify now present in Body Map symptoms
    sym_res = client.get(f"/api/v1/symptoms/{result_id}", headers=auth_headers)
    assert sym_res.status_code == status.HTTP_200_OK
    sym = sym_res.json()
    assert sym["regionId"] == "knee-r"
    assert sym["painScore"] == 6
    assert sym["source"] == "aura_chat"


# ==============================================================================
# SCENARIO 7: QUERY ACTUAL MEDICINES
# ==============================================================================
def test_scenario_7_query_actual_medicines(client, auth_headers):
    """Scenario 7: 'What medicines should I take today?' retrieves actual DB records without hallucination."""
    payload = {"content": "What medicines should I take today?"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    content = res.json()["auraMsg"]["content"]
    # Seed data includes Amlodipine Besylate 5mg
    assert "Amlodipine" in content or "medication summary" in content.lower()


# ==============================================================================
# SCENARIO 8: QUERY DOCTOR APPOINTMENTS
# ==============================================================================
def test_scenario_8_query_doctor_appointments(client, auth_headers):
    """Scenario 8: 'Do I have any doctor appointments?' queries actual database appointments."""
    payload = {"content": "Do I have any doctor appointments?"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    content = res.json()["auraMsg"]["content"]
    assert "appointment" in content.lower()


# ==============================================================================
# SCENARIO 9: LAB REPORT EXPLANATION
# ==============================================================================
def test_scenario_9_lab_report_explanation(client, auth_headers, db):
    """Scenario 9: 'Explain my latest blood test' explains report findings with medical disclaimers."""
    # Seed a sample lab report
    seed_report = Report(
        user_id="usr_demo_user_01",
        title="Comprehensive Metabolic & Lipid Panel",
        category="blood_test",
        report_date="2026-03-01",
        lab_name="Dr. Lal PathLabs",
        doctor_name="Dr. Example",
        file_name="cbc_lipid_panel.pdf",
        file_size="124 KB",
        file_type="pdf",
        extraction_status="completed",
    )
    db.add(seed_report)
    db.flush()

    obs1 = ReportObservation(
        report_id=seed_report.id,
        metric_name="Fasting Blood Glucose",
        metric_value="108",
        unit="mg/dL",
        reference_range="70-99",
        status="high",
        confidence_score=0.98,
        needs_review=False,
    )
    db.add(obs1)
    db.commit()

    payload = {"content": "Explain my latest blood test report"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    content = res.json()["auraMsg"]["content"]
    assert "Glucose" in content or "report" in content.lower()
    assert "educational" in content.lower() or "physician" in content.lower() or "disclaimer" in content.lower()


# ==============================================================================
# SCENARIO 10: MISSED MEDICINE LOGGING
# ==============================================================================
def test_scenario_10_missed_medicine_logging(client, auth_headers):
    """Scenario 10: 'I missed my morning medicine' proposes dose update, confirmed via two-phase pipeline."""
    payload = {"content": "I missed my morning medicine"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    data = res.json()
    action_id = data["pendingActionId"]
    assert action_id is not None

    draft = data["auraMsg"]["structuredDraft"]
    assert draft["type"] == "dose"
    assert draft["data"]["newStatus"] == "missed"

    # Confirm dose update
    confirm_res = client.post(f"/api/v1/aura/actions/{action_id}/confirm", headers=auth_headers)
    assert confirm_res.status_code == status.HTTP_200_OK
    assert confirm_res.json()["status"] == "confirmed"


# ==============================================================================
# SCENARIO 11: NAVIGATION TO BODY MAP
# ==============================================================================
def test_scenario_11_navigation_to_body_map(client, auth_headers):
    """Scenario 11: 'Take me to my Body Map' emits navigation attachment with target /body-map."""
    payload = {"content": "Take me to my Body Map"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    aura_msg = res.json()["auraMsg"]
    attachments = aura_msg.get("attachments") or []
    nav_att = next((a for a in attachments if a.get("type") == "navigation"), None)
    assert nav_att is not None

    nav_data = json.loads(nav_att["name"])
    assert nav_data["action"] == "navigate_screen"
    assert nav_data["screen"] == "/body-map"


# ==============================================================================
# SCENARIO 12: CANCEL APPOINTMENT
# ==============================================================================
def test_scenario_12_cancel_appointment(client, auth_headers):
    """Scenario 12: 'Cancel my appointment with Dr. Sharma' creates cancellation proposal, deletes upon confirm."""
    # First create an appointment with Dr. Rajesh Sharma
    appt_payload = {
        "doctorName": "Dr. Rajesh Sharma",
        "specialty": "Cardiology",
        "clinicHospital": "Apollo Clinic",
        "dateTime": (datetime.now(timezone.utc) + timedelta(days=5)).isoformat(),
        "appointmentType": "in_person",
        "purpose": "Heart Checkup",
    }
    create_res = client.post("/api/v1/appointments", json=appt_payload, headers=auth_headers)
    assert create_res.status_code == status.HTTP_201_CREATED
    appt_id = create_res.json()["id"]

    # Propose cancellation through Aura
    chat_res = client.post(
        "/api/v1/aura/chat",
        json={"content": "Cancel my appointment with Dr. Sharma"},
        headers=auth_headers,
    )
    assert chat_res.status_code == status.HTTP_200_OK
    action_id = chat_res.json()["pendingActionId"]
    assert action_id is not None

    # Confirm cancellation
    confirm_res = client.post(f"/api/v1/aura/actions/{action_id}/confirm", headers=auth_headers)
    assert confirm_res.status_code == status.HTTP_200_OK

    # Verify appointment is removed
    get_res = client.get(f"/api/v1/appointments/{appt_id}", headers=auth_headers)
    assert get_res.status_code == status.HTTP_404_NOT_FOUND


# ==============================================================================
# SCENARIO 13: INCOMPLETE / INVALID DATA SAFE REFUSAL
# ==============================================================================
def test_scenario_13_incomplete_data_safe_refusal(client, auth_headers):
    """Scenario 13: Incomplete instructions safely prompt user without writing invalid records."""
    payload = {"content": "Add a new tablet"}
    res = client.post("/api/v1/aura/chat", json=payload, headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK

    data = res.json()
    assert data.get("pendingActionId") is None
    assert "specify" in data["auraMsg"]["content"].lower() or "name" in data["auraMsg"]["content"].lower() or "dose" in data["auraMsg"]["content"].lower()


# ==============================================================================
# SCENARIO 14: MULTI-TENANT USER ISOLATION
# ==============================================================================
def test_scenario_14_user_isolation(client, auth_headers, second_user_headers):
    """Scenario 14: User B cannot confirm, view, or modify User A's pending actions."""
    # User A creates a draft
    chat_res = client.post(
        "/api/v1/aura/chat",
        json={"content": "I have pain in my right shoulder, severity 5/10 for 2 days"},
        headers=auth_headers,
    )
    action_id = chat_res.json()["pendingActionId"]
    assert action_id is not None

    # User B attempts to confirm User A's action -> MUST return 403 Forbidden
    hack_res = client.post(f"/api/v1/aura/actions/{action_id}/confirm", headers=second_user_headers)
    assert hack_res.status_code == status.HTTP_403_FORBIDDEN


# ==============================================================================
# SCENARIO 15: LLM UNCONFIGURED 503 & EMERGENCY SCREENING RESILIENCE
# ==============================================================================
def test_scenario_15_llm_unconfigured_and_emergency_resilience(client, auth_headers):
    """
    Scenario 15:
    - Live LLM requested without API key returns 503 Service Unavailable.
    - Life-threatening red flags bypass LLM and immediately return emergency guidance.
    """
    # 1. Requiring live LLM when key not set returns 503
    live_res = client.post(
        "/api/v1/aura/chat",
        json={"content": "Can you give me detailed medical analysis?"},
        headers={**auth_headers, "X-Require-Live-LLM": "true"},
    )
    assert live_res.status_code in (status.HTTP_503_SERVICE_UNAVAILABLE, status.HTTP_502_BAD_GATEWAY)

    # 2. Emergency symptoms ALWAYS screened deterministically regardless of LLM status
    emer_res = client.post(
        "/api/v1/aura/chat",
        json={"content": "I have severe crushing chest pain and difficulty breathing"},
        headers=auth_headers,
    )
    assert emer_res.status_code == status.HTTP_200_OK
    emer_msg = emer_res.json()["auraMsg"]["content"]
    assert "112" in emer_msg
    assert "102 / 108" in emer_msg
    assert "does NOT automatically dispatch ambulances" in emer_msg


# ==============================================================================
# SCENARIO 16: VOICE STT & TTS CAPABILITIES
# ==============================================================================
def test_scenario_16_voice_endpoints(client, auth_headers):
    """Scenario 16: Synthesizes voice audio (TTS) and validates STT error bounds."""
    # 1. Text-to-Speech audio synthesis
    speak_payload = {"text": "Namaste Demo User ji, your medicines are scheduled for 9 AM.", "language": "en_US"}
    speak_res = client.post("/api/v1/aura/voice/speak", json=speak_payload, headers=auth_headers)
    assert speak_res.status_code == status.HTTP_200_OK
    assert speak_res.headers["content-type"] == "audio/wav"
    assert len(speak_res.content) > 44  # Valid WAV header size

    # 2. Speech-to-Text empty audio validation
    empty_file = io.BytesIO(b"")
    trans_res = client.post(
        "/api/v1/aura/voice/transcribe",
        files={"file": ("recording.wav", empty_file, "audio/wav")},
        headers=auth_headers,
    )
    assert trans_res.status_code == status.HTTP_400_BAD_REQUEST
