from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import pytest
from fastapi import status
from sqlalchemy import create_engine, text

from app.core.database import ensure_schema_compatible
from app.models.medication import Dose
from app.models.reminder import Notification, Reminder
from app.services.medication_service import medication_service
from app.services.reminder_service import reminder_service


@pytest.fixture
def auth_headers(client, seeded_db):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == status.HTTP_200_OK
    return {"Authorization": f"Bearer {login_res.json()['accessToken']}"}


@pytest.fixture
def clean_user_headers(client, db):
    reg_payload = {
        "name": "Sita Devi",
        "email": "sita.devi@example.com",
        "phone": "+91 98765 11223",
        "age": 71,
        "gender": "Female",
        "city": "Hyderabad",
        "password": "StrongPassword123#",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == status.HTTP_201_CREATED
    return {"Authorization": f"Bearer {reg_res.json()['accessToken']}"}


def test_voice_and_reminder_preferences_persistence(client, auth_headers):
    initial_res = client.get("/api/v1/users/me/preferences", headers=auth_headers)
    assert initial_res.status_code == status.HTTP_200_OK
    assert initial_res.json()["wakePhrase"] == "Hey Siri"

    update_res = client.patch(
        "/api/v1/users/me/preferences",
        headers=auth_headers,
        json={
            "wakeWordEnabled": True,
            "wakePhrase": "Hi Aura",
            "autoVoiceResponse": True,
            "autoSubmitVoice": False,
            "voiceSilenceTimeoutMs": 2500,
            "snoozeIntervalMinutes": 15,
            "soundNotificationsEnabled": False,
            "browserNotificationsEnabled": True,
            "timezone": "Asia/Kolkata",
        },
    )
    assert update_res.status_code == status.HTTP_200_OK
    data = update_res.json()
    assert data["wakeWordEnabled"] is True
    assert data["wakePhrase"] == "Hi Aura"
    assert data["autoSubmitVoice"] is False
    assert data["voiceSilenceTimeoutMs"] == 2500
    assert data["snoozeIntervalMinutes"] == 15
    assert data["soundNotificationsEnabled"] is False
    assert data["browserNotificationsEnabled"] is True
    assert data["timezone"] == "Asia/Kolkata"

    get_res = client.get("/api/v1/users/me/preferences", headers=auth_headers)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["wakePhrase"] == "Hi Aura"
    assert get_res.json()["snoozeIntervalMinutes"] == 15


def test_sqlite_schema_migration_adds_snoozed_constraint_and_columns():
    legacy_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    with legacy_engine.begin() as conn:
        conn.execute(text("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)"))
        conn.execute(
            text(
                """
                CREATE TABLE profiles (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id VARCHAR(36) NOT NULL,
                    full_name VARCHAR(128) NOT NULL,
                    font_size VARCHAR(32) NOT NULL DEFAULT 'normal',
                    high_contrast BOOLEAN NOT NULL DEFAULT 0,
                    voice_hints BOOLEAN NOT NULL DEFAULT 1,
                    sms_notifications BOOLEAN NOT NULL DEFAULT 1,
                    whatsapp_alerts BOOLEAN NOT NULL DEFAULT 1,
                    email_summary BOOLEAN NOT NULL DEFAULT 1,
                    caregiver_sync BOOLEAN NOT NULL DEFAULT 1,
                    wake_phrase VARCHAR(32) NOT NULL DEFAULT 'Hey Aura'
                )
                """
            )
        )
        conn.execute(text("CREATE TABLE medications (id VARCHAR(36) PRIMARY KEY)"))
        conn.execute(text("CREATE TABLE schedules (id VARCHAR(36) PRIMARY KEY)"))
        conn.execute(
            text(
                """
                CREATE TABLE reminders (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id VARCHAR(36) NOT NULL,
                    reminder_type VARCHAR(32) NOT NULL DEFAULT 'custom',
                    title VARCHAR(180) NOT NULL,
                    scheduled_time VARCHAR(8) NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE notifications (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id VARCHAR(36) NOT NULL,
                    title VARCHAR(180) NOT NULL,
                    message TEXT NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE doses (
                    id VARCHAR(36) PRIMARY KEY,
                    medication_id VARCHAR(36) NOT NULL REFERENCES medications(id),
                    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
                    schedule_id VARCHAR(36) REFERENCES schedules(id),
                    dosage VARCHAR(64) NOT NULL,
                    scheduled_time VARCHAR(8) NOT NULL,
                    scheduled_slot VARCHAR(24) NOT NULL,
                    instructions VARCHAR(24) NOT NULL,
                    status VARCHAR(16) NOT NULL DEFAULT 'pending',
                    taken_at DATETIME,
                    dose_date VARCHAR(10) NOT NULL,
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT chk_dose_status CHECK (status IN ('taken', 'missed', 'skipped', 'pending')),
                    CONSTRAINT chk_dose_slot CHECK (scheduled_slot IN ('morning', 'afternoon', 'evening', 'night'))
                )
                """
            )
        )
        conn.execute(text("INSERT INTO users (id) VALUES ('u1')"))
        conn.execute(
            text(
                "INSERT INTO profiles (id, user_id, full_name, wake_phrase) VALUES "
                "('p1', 'u1', 'Demo User', 'Hey Aura'), "
                "('p2', 'u1', 'Custom User', 'Hi Aura')"
            )
        )
        conn.execute(text("INSERT INTO medications (id) VALUES ('m1')"))
        conn.execute(
            text(
                "INSERT INTO doses (id, medication_id, user_id, dosage, scheduled_time, scheduled_slot, instructions, status, dose_date) "
                "VALUES ('d1', 'm1', 'u1', '500mg', '09:00', 'morning', 'after_meal', 'pending', '2026-11-12')"
            )
        )

    ensure_schema_compatible(legacy_engine)

    with legacy_engine.begin() as conn:
        conn.execute(text("UPDATE doses SET status='snoozed', snooze_count=1 WHERE id='d1'"))
        row = conn.execute(text("SELECT status, snooze_count FROM doses WHERE id='d1'")).fetchone()
        assert row == ("snoozed", 1)
        prof_cols = {r[1] for r in conn.execute(text("PRAGMA table_info(profiles)")).fetchall()}
        assert "wake_word_enabled" in prof_cols
        assert "snooze_interval_minutes" in prof_cols
        wake_phrases = conn.execute(
            text("SELECT wake_phrase FROM profiles ORDER BY id")
        ).fetchall()
        assert wake_phrases == [("Hey Siri",), ("Hi Aura",)]


def test_due_reminders_snooze_and_reconciliation_lifecycle(client, clean_user_headers, db):
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    tomorrow_ist = (datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)).isoformat()

    # 1. Create active medicine due early morning (00:05) + inactive future medicine
    res_due = client.post(
        "/api/v1/medications",
        headers=clean_user_headers,
        json={
            "name": "Metformin",
            "dosage": "500mg",
            "form": "tablet",
            "frequency": "once_daily",
            "instructions": "after_meal",
            "purpose": "Sugar control",
            "prescribedBy": "Dr. Example",
            "startDate": today_ist,
            "scheduledTimes": ["00:05"],
            "currentStock": 30,
        },
    )
    assert res_due.status_code == status.HTTP_201_CREATED
    med_id = res_due.json()["id"]

    res_future = client.post(
        "/api/v1/medications",
        headers=clean_user_headers,
        json={
            "name": "Vitamin D",
            "dosage": "1000 IU",
            "form": "capsule",
            "frequency": "once_daily",
            "instructions": "with_meal",
            "purpose": "Bone health",
            "prescribedBy": "Dr. Example",
            "startDate": tomorrow_ist,
            "scheduledTimes": ["00:10"],
            "currentStock": 30,
        },
    )
    assert res_future.status_code == status.HTTP_201_CREATED

    # Future start_date medicine must not be due today
    due_res = client.get("/api/v1/medications/reminders/due", headers=clean_user_headers)
    assert due_res.status_code == status.HTTP_200_OK
    due_items = due_res.json()
    assert len(due_items) == 1
    assert due_items[0]["medicationName"] == "Metformin"
    dose_id = due_items[0]["doseId"]

    # 2. Trigger background scheduler twice at same time -> deduplicates notifications
    now_ist = datetime.now(ZoneInfo("Asia/Kolkata")).replace(hour=10, minute=0, second=0, microsecond=0)
    reminder_service._check_and_trigger_due_reminders(db=db, now_override=now_ist)
    reminder_service._check_and_trigger_due_reminders(db=db, now_override=now_ist)
    notifs = db.query(Notification).filter(Notification.title.contains("Metformin")).all()
    assert len(notifs) == 1

    # Verify dose was NOT auto-marked taken by scheduler
    dose_obj = db.query(Dose).filter(Dose.id == dose_id).first()
    assert dose_obj.status == "pending"

    # 3. Snooze dose -> no longer in due list while snooze active
    snz_res = client.post(
        f"/api/v1/medications/doses/{dose_id}/snooze",
        headers=clean_user_headers,
        json={"minutes": 15},
    )
    assert snz_res.status_code == status.HTTP_200_OK
    assert snz_res.json()["status"] == "snoozed"
    assert snz_res.json()["snoozeCount"] == 1

    due_after_snz = client.get("/api/v1/medications/reminders/due", headers=clean_user_headers).json()
    assert len(due_after_snz) == 0

    # Simulate snooze timer expiring -> reappears cleanly
    dose_obj = db.query(Dose).filter(Dose.id == dose_id).first()
    dose_obj.snoozed_until = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    due_after_expire = client.get("/api/v1/medications/reminders/due", headers=clean_user_headers).json()
    assert len(due_after_expire) == 1
    assert due_after_expire[0]["doseId"] == dose_id

    # 4. Deactivate medication -> linked reminders & today's un-taken dose stop triggering
    deact_res = client.patch(
        f"/api/v1/medications/{med_id}",
        headers=clean_user_headers,
        json={"isActive": False},
    )
    assert deact_res.status_code == status.HTTP_200_OK
    assert db.query(Reminder).filter(Reminder.medication_id == med_id).count() == 0
    assert client.get("/api/v1/medications/reminders/due", headers=clean_user_headers).json() == []


def test_missed_dose_never_auto_marked_taken_on_day_rollover(client, clean_user_headers, db):
    yesterday_ist = (datetime.now(ZoneInfo("Asia/Kolkata")).date() - timedelta(days=1)).isoformat()
    create_res = client.post(
        "/api/v1/medications",
        headers=clean_user_headers,
        json={
            "name": "Amlodipine",
            "dosage": "5mg",
            "form": "tablet",
            "frequency": "once_daily",
            "instructions": "after_meal",
            "purpose": "Blood pressure",
            "prescribedBy": "Dr. Example",
            "startDate": yesterday_ist,
            "scheduledTimes": ["09:00"],
            "currentStock": 30,
        },
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    med_id = create_res.json()["id"]

    me_res = client.get("/api/v1/auth/me", headers=clean_user_headers)
    user_id = me_res.json()["id"]
    yest_doses = medication_service.generate_doses_for_date(db, user_id, yesterday_ist)
    assert len(yest_doses) == 1
    assert yest_doses[0].status == "missed"
    assert yest_doses[0].medication_id == med_id


def test_aura_schedule_intelligence_and_dose_confirmation(client, clean_user_headers):
    # 1. No medicines yet -> honest empty response
    empty_res = client.post(
        "/api/v1/aura/chat",
        headers=clean_user_headers,
        json={"message": "What medicine do I need to take next?"},
    )
    assert empty_res.status_code == status.HTTP_200_OK
    assert "don't have any upcoming medicines scheduled right now" in empty_res.json()["auraMsg"]["content"].lower()

    # 2. Add two scheduled doses (morning taken, evening 20:00 pending)
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    client.post(
        "/api/v1/medications",
        headers=clean_user_headers,
        json={
            "name": "Telmisartan",
            "dosage": "40mg",
            "form": "tablet",
            "frequency": "twice_daily",
            "instructions": "after_meal",
            "purpose": "BP control",
            "prescribedBy": "Dr. Example",
            "startDate": today_ist,
            "scheduledTimes": ["08:00", "20:00"],
            "currentStock": 30,
        },
    )

    doses = client.get("/api/v1/medications/doses/today", headers=clean_user_headers).json()
    assert len(doses) == 2
    morning_dose = next(d for d in doses if d["scheduledTime"] == "08:00")
    client.post(
        f"/api/v1/medications/doses/{morning_dose['id']}/status",
        headers=clean_user_headers,
        json={"status": "taken"},
    )

    queries_and_expected = [
        ("What is my next medicine, and when should I take it?", "telmisartan"),
        ("What medicines are scheduled at 8 PM?", "8:00 pm"),
        ("What medicines have I already taken?", "telmisartan"),
        ("What medicines do I have tomorrow?", "8:00 am"),
        ("What is my morning medicine?", "8:00 am"),
        ("Did I miss any medicines today?", "telmisartan"),
    ]
    for q, expected_substr in queries_and_expected:
        r = client.post("/api/v1/aura/chat", headers=clean_user_headers, json={"message": q})
        assert r.status_code == status.HTTP_200_OK
        reply = r.json()["auraMsg"]["content"].lower()
        assert expected_substr in reply, f"Expected '{expected_substr}' in reply for '{q}', got: {reply}"
        assert "dolo 650" not in reply

    # 3. Saying "I have taken my medicine" MUST ask confirmation and NOT auto-mark taken
    take_res = client.post(
        "/api/v1/aura/chat",
        headers=clean_user_headers,
        json={"message": "I have taken my medicine"},
    )
    assert take_res.status_code == status.HTTP_200_OK
    aura_msg = take_res.json()["auraMsg"]
    assert aura_msg["structuredDraft"] is not None
    assert aura_msg["structuredDraft"]["type"] == "dose"
    action_id = aura_msg["structuredDraft"]["data"]["actionId"]

    # Confirm evening dose is still pending BEFORE user confirms
    evening_before = next(
        d for d in client.get("/api/v1/medications/doses/today", headers=clean_user_headers).json()
        if d["scheduledTime"] == "20:00"
    )
    assert evening_before["status"] == "pending"

    # Confirm draft -> now evening dose is marked taken
    conf_res = client.post(f"/api/v1/aura/actions/{action_id}/confirm", headers=clean_user_headers)
    assert conf_res.status_code == status.HTTP_200_OK

    evening_after = next(
        d for d in client.get("/api/v1/medications/doses/today", headers=clean_user_headers).json()
        if d["scheduledTime"] == "20:00"
    )
    assert evening_after["status"] == "taken"


def test_aura_voice_speak_returns_wav_and_engine_header(client, auth_headers):
    res = client.post(
        "/api/v1/aura/voice/speak",
        headers=auth_headers,
        json={"text": "Take Telmisartan 40mg at 8:00 PM.", "language": "en_US"},
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.headers["content-type"].startswith("audio/wav")
    assert res.headers.get("x-tts-engine") in ("piper", "fallback_chime")
    assert len(res.content) > 100

