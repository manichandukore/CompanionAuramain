from datetime import datetime, timedelta, timezone
import pytest
from fastapi import status

from app.models.appointment import Appointment
from app.models.audit import AuditLog
from app.models.aura import Conversation, Message, PendingAction
from app.models.check_in import CheckIn
from app.models.medication import Dose, Medication, Schedule
from app.models.report import Report, ReportObservation
from app.models.symptom import Symptom, SymptomHistory
from app.models.user import User
from app.services.brevo_service import brevo_service


@pytest.fixture
def auth_headers(client, seeded_db):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == status.HTTP_200_OK
    token = login_res.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def test_daily_summary_preview_aggregates_all_today_activity(client, db, auth_headers):
    """Verify preview collects medicines, check-in, new/changed/resolved pain, reports, appointments, and Aura chat."""
    user = db.query(User).filter(User.email == "senior@example.com").first()
    assert user is not None

    now_utc = datetime.now(timezone.utc)
    ist_today = (now_utc + timedelta(hours=5, minutes=30)).date().isoformat()

    # 1. Add a new medication + taken dose today + upcoming dose today
    med = Medication(
        user_id=user.id,
        name="Dolo TestTab",
        dosage="650 mg",
        form="tablet",
        frequency="twice_daily",
        instructions="after_meal",
        purpose="Fever & Pain",
        prescribed_by="Dr. Example",
        start_date=ist_today,
        current_stock=10,
        is_active=True,
    )
    db.add(med)
    db.flush()

    sched_taken = Schedule(
        medication_id=med.id,
        user_id=user.id,
        scheduled_time="08:00",
        scheduled_slot="morning",
        dosage_amount="650 mg",
        is_active=True,
    )
    sched_upcoming = Schedule(
        medication_id=med.id,
        user_id=user.id,
        scheduled_time="23:45",
        scheduled_slot="night",
        dosage_amount="650 mg",
        is_active=True,
    )
    db.add_all([sched_taken, sched_upcoming])
    db.flush()

    dose_taken = Dose(
        medication_id=med.id,
        user_id=user.id,
        schedule_id=sched_taken.id,
        dosage="650 mg",
        scheduled_time="08:00",
        scheduled_slot="morning",
        instructions="after_meal",
        status="taken",
        taken_at=now_utc,
        dose_date=ist_today,
    )
    dose_upcoming = Dose(
        medication_id=med.id,
        user_id=user.id,
        schedule_id=sched_upcoming.id,
        dosage="650 mg",
        scheduled_time="23:45",
        scheduled_slot="night",
        instructions="after_meal",
        status="pending",
        dose_date=ist_today,
    )
    db.add_all([dose_taken, dose_upcoming])

    # 2. Check-in today (seed may already include morning check-in, so add evening)
    chk = CheckIn(
        user_id=user.id,
        checkin_date=ist_today,
        time_of_day="evening",
        mood="good",
        sleep_hours=7.5,
        sleep_quality="sound",
        energy_level="normal",
        systolic_bp=128,
        diastolic_bp=82,
        blood_sugar=116,
        blood_sugar_type="fasting",
        pain_score=2,
        symptom_notes="Morning walk completed",
        water_glasses=6,
    )
    db.add(chk)

    # 3. Pain logs: 1 new today, 1 old updated today, 1 old resolved today
    new_sym = Symptom(
        user_id=user.id,
        region_id="neck",
        region_name="Neck",
        anatomical_side="midline",
        symptom_name="Neck Stiffness",
        pain_score=5,
        pain_type="stiffness",
        onset_duration="since morning",
        frequency="intermittent",
        status="monitoring",
        source="manual_entry",
        logged_at=now_utc,
    )
    old_changed_sym = Symptom(
        user_id=user.id,
        region_id="lower_back",
        region_name="Lower Back",
        anatomical_side="midline",
        symptom_name="Lower Back Ache",
        pain_score=6,
        pain_type="dull-ache",
        onset_duration="3 days",
        frequency="on-movement",
        status="attention",
        source="manual_entry",
        logged_at=now_utc - timedelta(days=3),
    )
    old_resolved_sym = Symptom(
        user_id=user.id,
        region_id="head",
        region_name="Head",
        anatomical_side="midline",
        symptom_name="Mild Tension Headache",
        pain_score=1,
        pain_type="throbbing",
        onset_duration="5 days",
        frequency="intermittent",
        status="resolved",
        source="manual_entry",
        logged_at=now_utc - timedelta(days=5),
        resolved_at=now_utc,
    )
    db.add_all([new_sym, old_changed_sym, old_resolved_sym])
    db.flush()

    db.add(
        SymptomHistory(
            symptom_id=old_changed_sym.id,
            user_id=user.id,
            previous_status="monitoring",
            new_status="attention",
            pain_score=6,
            notes="Felt tighter after climbing stairs",
            changed_by=user.id,
        )
    )
    db.add(
        SymptomHistory(
            symptom_id=old_resolved_sym.id,
            user_id=user.id,
            previous_status="monitoring",
            new_status="resolved",
            pain_score=1,
            notes="Headache completely gone now",
            changed_by=user.id,
        )
    )

    # 4. Medical report uploaded today with high lab observation
    rep = Report(
        user_id=user.id,
        title="Lipid Profile Panel",
        category="blood_test",
        report_date=ist_today,
        lab_name="Apollo Diagnostics",
        doctor_name="Dr. Example",
        file_name="lipid.pdf",
        file_size="12 KB",
        file_type="pdf",
        extraction_status="completed",
        summary_note="Mildly elevated LDL cholesterol",
        uploaded_at=now_utc,
    )
    db.add(rep)
    db.flush()
    db.add(
        ReportObservation(
            report_id=rep.id,
            metric_name="LDL Cholesterol",
            metric_value="162",
            unit="mg/dL",
            reference_range="< 100",
            status="high",
            needs_review=False,
        )
    )

    # 5. Appointment scheduled today
    appt = Appointment(
        user_id=user.id,
        doctor_name="Dr. Kavita Rao",
        specialty="General Medicine",
        clinic_hospital="Max Hospital Saket",
        date_time=now_utc + timedelta(hours=2),
        appointment_type="in_person",
        status="upcoming",
        purpose="Routine sugar & cholesterol review",
    )
    db.add(appt)

    # 6. Aura AI chatbot conversation + confirmed action today
    conv = Conversation(
        user_id=user.id,
        title="Evening Check",
        last_message_snippet="Should I take Dolo after dinner?",
    )
    db.add(conv)
    db.flush()
    m1 = Message(
        conversation_id=conv.id,
        sender="user",
        content="Should I take Dolo after dinner?",
        timestamp_label="08:10 PM",
    )
    m2 = Message(
        conversation_id=conv.id,
        sender="aura",
        content="Yes Elder ji, please take Dolo 650 mg after your evening meal.",
        timestamp_label="08:10 PM",
    )
    db.add_all([m1, m2])
    db.flush()
    db.add(
        PendingAction(
            user_id=user.id,
            conversation_id=conv.id,
            message_id=m2.id,
            action_type="medication",
            status="confirmed",
            payload={"name": "Dolo TestTab"},
            preview={"title": "Dolo TestTab 650 mg"},
            expires_at=now_utc + timedelta(hours=1),
            confirmed_at=now_utc,
        )
    )
    db.commit()

    # Fetch preview via primary route & alias
    res = client.get("/api/v1/emergency/daily-summary", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    alias_res = client.get("/api/v1/emergency-contacts/daily-summary", headers=auth_headers)
    assert alias_res.status_code == status.HTTP_200_OK

    m = data["metrics"]
    assert m["dosesTaken"] >= 1
    assert m["medicationsAddedToday"] >= 1
    assert m["checkinsToday"] >= 1
    assert m["newPainsToday"] >= 1
    assert m["painChangesToday"] >= 1
    assert m["painsResolvedToday"] >= 1
    assert m["reportsAddedToday"] >= 1
    assert m["appointmentsToday"] >= 1
    assert m["chatMessagesToday"] >= 2
    assert m["chatbotActionsToday"] >= 1

    plain = data["plainTextSummary"]
    assert "Dolo TestTab" in plain
    assert "Neck Stiffness" in plain
    assert "Lower Back Ache" in plain
    assert "Mild Tension Headache" in plain
    assert "RESOLVED TODAY" in plain
    assert "Lipid Profile Panel" in plain
    assert "LDL Cholesterol: 162 mg/dL [HIGH]" in plain
    assert "Dr. Kavita Rao" in plain
    assert "Should I take Dolo after dinner?" in plain


def test_send_daily_summary_email_dispatches_and_audits(client, db, auth_headers, monkeypatch):
    """Sending today's summary emails contacts with emails, preserves selection, and writes AuditLog."""
    # Ensure one contact with email and one without email
    c_with_email = client.post(
        "/api/v1/emergency/contacts",
        headers=auth_headers,
        json={
            "name": "Priya Caregiver",
            "relationship": "Daughter",
            "phone": "+91 98111 22334",
            "email": "priya.caregiver@example.com",
            "isPrimary": False,
        },
    )
    assert c_with_email.status_code == status.HTTP_201_CREATED
    priya_id = c_with_email.json()["id"]

    c_no_email = client.post(
        "/api/v1/emergency/contacts",
        headers=auth_headers,
        json={
            "name": "Ramesh Neighbor",
            "relationship": "Neighbor",
            "phone": "+91 98111 99887",
            "isPrimary": False,
        },
    )
    assert c_no_email.status_code == status.HTTP_201_CREATED

    captured_calls = []

    def fake_send_batch(summary_data, contacts, custom_note=None):
        captured_calls.append((summary_data, contacts, custom_note))
        return [
            {
                "status": "sent",
                "recipient": c["email"],
                "name": c["name"],
                "contactId": c["id"],
                "relationship": c.get("relationship"),
                "messageId": "msg-test-123",
            }
            for c in contacts
        ]

    monkeypatch.setattr(brevo_service, "send_daily_summary_batch", fake_send_batch)

    send_res = client.post(
        "/api/v1/emergency/daily-summary/send",
        headers=auth_headers,
        json={"contactIds": [priya_id], "customNote": "Walked 20 minutes cleanly!"},
    )
    assert send_res.status_code == status.HTTP_200_OK
    body = send_res.json()

    assert body["totalTargeted"] == 1
    assert body["sentCount"] == 1
    assert body["failedCount"] == 0
    assert len(body["recipients"]) == 1
    assert body["recipients"][0]["email"] == "priya.caregiver@example.com"
    assert len(captured_calls) == 1
    assert captured_calls[0][2] == "Walked 20 minutes cleanly!"

    audit_entry = (
        db.query(AuditLog)
        .filter(AuditLog.action == "DAILY_SUMMARY_EMAILED")
        .first()
    )
    assert audit_entry is not None
    assert "priya.caregiver@example.com" in (audit_entry.details or {}).get("recipients", [])


def test_send_daily_summary_requires_contact_with_email(client):
    """User with no contact emails receives a clear 400 validation error."""
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Sita Devi",
            "email": "sita.devi@example.com",
            "phone": "+91 99001 11223",
            "age": 69,
            "gender": "Female",
            "city": "Pune",
            "password": "StrongPassword123#",
        },
    )
    assert reg_res.status_code == status.HTTP_201_CREATED
    headers = {"Authorization": f"Bearer {reg_res.json()['accessToken']}"}

    c_res = client.post(
        "/api/v1/emergency/contacts",
        headers=headers,
        json={
            "name": "Local Guard",
            "relationship": "Security",
            "phone": "+91 99001 00000",
        },
    )
    assert c_res.status_code == status.HTTP_201_CREATED

    err_res = client.post(
        "/api/v1/emergency-contacts/daily-summary/send",
        headers=headers,
        json={},
    )
    assert err_res.status_code == status.HTTP_400_BAD_REQUEST
    assert "email address" in err_res.json()["detail"].lower()


def test_brevo_daily_summary_html_escapes_dynamic_content():
    """Ensure dynamic summary notes and items are HTML-escaped inside email template."""
    html_out = brevo_service._build_daily_summary_html(
        summary_data={
            "elder_name": "Elder <script>alert(1)</script>",
            "elder_phone": "+91 00000 00000",
            "elder_city": "New Delhi",
            "summary_date_label": "Wednesday, 11 Nov 2026",
            "headline": "Headline <b>test</b>",
            "metrics": {"doses_taken": 1, "doses_total": 2},
            "sections": [
                {
                    "title": "Aura AI Chatbot",
                    "summary_line": "1 message",
                    "status": "good",
                    "items": ['User said: "<img src=x onerror=alert(1)>"'],
                }
            ],
        },
        contact_name="Caregiver & Co",
        custom_note="Note with <script>bad()</script>",
    )
    assert "<script>alert(1)</script>" not in html_out
    assert "<script>bad()</script>" not in html_out
    assert "&lt;script&gt;bad()&lt;/script&gt;" in html_out
    assert "&lt;img src=x onerror=alert(1)&gt;" in html_out
