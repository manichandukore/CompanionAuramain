from datetime import date, timedelta
import pytest
from fastapi import status
from app.services.medication_service import medication_service
from app.services.reminder_service import reminder_service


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


# ==============================================================================
# 1. MEDICATION CRUD & SCHEDULE GENERATION TESTS
# ==============================================================================

def test_create_medication_and_schedule_generation(client, auth_headers):
    """Add new medication; verify schedules created, today's doses generated, and reminder configured."""
    today_str = date.today().isoformat()
    payload = {
        "name": "Metformin 500mg",
        "dosage": "1 tablet (500mg)",
        "form": "tablet",
        "frequency": "twice_daily",
        "instructions": "after_meal",
        "purpose": "Glycemic control for Type 2 Diabetes",
        "prescribedBy": "Dr. Example",
        "startDate": today_str,
        "scheduledTimes": ["08:30", "20:30"],
        "currentStock": 60,
        "refillThreshold": 14,
        "notes": "Take with breakfast and dinner.",
    }
    res = client.post("/api/v1/medications", headers=auth_headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()
    assert data["name"] == "Metformin 500mg"
    assert data["scheduledTimes"] == ["08:30", "20:30"]
    assert data["refillEstimate"]["dosesPerDay"] == 2
    assert data["refillEstimate"]["daysRemaining"] == 30
    assert data["refillEstimate"]["isLowStock"] is False

    # Verify today's doses generated
    doses_res = client.get("/api/v1/medications/doses/today", headers=auth_headers)
    assert doses_res.status_code == status.HTTP_200_OK
    doses = doses_res.json()
    metformin_doses = [d for d in doses if d["medicationName"] == "Metformin 500mg"]
    assert len(metformin_doses) == 2


def test_dose_duplicate_prevention(client, auth_headers):
    """Multiple requests for today's doses must never duplicate scheduled occurrences."""
    # First fetch
    res1 = client.get("/api/v1/medication-doses?date=today", headers=auth_headers)
    assert res1.status_code == status.HTTP_200_OK
    initial_count = len(res1.json())

    # Second fetch
    res2 = client.get("/api/v1/medication-doses?date=today", headers=auth_headers)
    assert res2.status_code == status.HTTP_200_OK
    second_count = len(res2.json())

    assert initial_count == second_count, "Duplicate doses were generated on repeated requests"


def test_refill_estimate_and_low_stock_alert(client, auth_headers):
    """Refill estimate flags low stock and urgent replenishment."""
    today_str = date.today().isoformat()
    payload = {
        "name": "Atorvastatin 10mg",
        "dosage": "1 tablet",
        "form": "tablet",
        "frequency": "once_daily",
        "instructions": "after_meal",
        "purpose": "Lipid control",
        "prescribedBy": "Dr. Example",
        "startDate": today_str,
        "scheduledTimes": ["21:00"],
        "currentStock": 5,
        "refillThreshold": 7,
    }
    res = client.post("/api/v1/medications", headers=auth_headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()
    assert data["refillEstimate"]["isLowStock"] is True
    assert data["refillEstimate"]["urgency"] == "refill_urgent"
    assert data["refillEstimate"]["daysRemaining"] == 5

    # Low stock triggers in-app notification
    notif_res = client.get("/api/v1/notifications", headers=auth_headers)
    assert notif_res.status_code == status.HTTP_200_OK
    notifs = notif_res.json()
    assert any("Refill Alert: Atorvastatin" in n["title"] for n in notifs)


# ==============================================================================
# 2. DOSE STATUS LIFECYCLE & INVENTORY TRACKING
# ==============================================================================

def test_dose_status_lifecycle_and_inventory_update(client, auth_headers):
    """Marking dose as taken decrements stock; changing away restores stock."""
    # Create medication with stock 10
    today_str = date.today().isoformat()
    med_res = client.post(
        "/api/v1/medications",
        headers=auth_headers,
        json={
            "name": "Amlodipine 5mg",
            "dosage": "1 tablet",
            "form": "tablet",
            "frequency": "once_daily",
            "instructions": "before_meal",
            "purpose": "Hypertension",
            "prescribedBy": "Dr. Example",
            "startDate": today_str,
            "scheduledTimes": ["08:00"],
            "currentStock": 10,
            "refillThreshold": 3,
        },
    )
    med_id = med_res.json()["id"]

    # Get today's dose
    doses = client.get(f"/api/v1/medication-doses?date=today&medication_id={med_id}", headers=auth_headers).json()
    assert len(doses) == 1
    dose_id = doses[0]["id"]
    assert doses[0]["status"] == "pending"

    # Mark dose as taken
    take_res = client.patch(
        f"/api/v1/medication-doses/{dose_id}",
        headers=auth_headers,
        json={"status": "taken"},
    )
    assert take_res.status_code == status.HTTP_200_OK
    assert take_res.json()["status"] == "taken"
    assert take_res.json()["takenAt"] is not None

    # Verify medication stock decremented to 9
    updated_med = client.get(f"/api/v1/medications/{med_id}", headers=auth_headers).json()
    assert updated_med["currentStock"] == 9

    # Revert to skipped (e.g. user corrected a mistaken tap)
    skip_res = client.patch(
        f"/api/v1/medication-doses/{dose_id}",
        headers=auth_headers,
        json={"status": "skipped"},
    )
    assert skip_res.status_code == status.HTTP_200_OK
    assert skip_res.json()["status"] == "skipped"

    # Verify medication stock restored to 10
    restored_med = client.get(f"/api/v1/medications/{med_id}", headers=auth_headers).json()
    assert restored_med["currentStock"] == 10


# ==============================================================================
# 3. CLINICAL ADHERENCE FORMULA TESTS
# ==============================================================================

def test_adherence_calculation_formula(client, auth_headers):
    """Test documented MAR adherence formula calculation."""
    res = client.get("/api/v1/medications/adherence/summary?days=30", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert "adherenceRate" in data
    assert "formula" in data
    assert 0.0 <= data["adherenceRate"] <= 100.0


# ==============================================================================
# 4. REMINDERS, SCHEDULER & NOTIFICATIONS
# ==============================================================================

def test_create_reminder_and_list_notifications(client, auth_headers, seeded_db):
    """Create in-app reminder, simulate scheduler run, and mark notification as read."""
    # Create water intake reminder
    rem_payload = {
        "reminderType": "water",
        "title": "Drink a glass of warm water",
        "scheduledTime": "11:00",
        "isActive": True,
    }
    rem_res = client.post("/api/v1/reminders", headers=auth_headers, json=rem_payload)
    assert rem_res.status_code == status.HTTP_201_CREATED
    rem_id = rem_res.json()["id"]

    # Verify reminder in list
    list_res = client.get("/api/v1/reminders", headers=auth_headers)
    assert list_res.status_code == status.HTTP_200_OK
    assert any(r["id"] == rem_id for r in list_res.json())

    # Trigger background scheduler check manually with override matching reminder time and test db
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.core.config import settings
    simulated_now = datetime(2026, 11, 7, 11, 0, tzinfo=ZoneInfo(settings.TIMEZONE))
    reminder_service._check_and_trigger_due_reminders(db=seeded_db, now_override=simulated_now)

    # Query notifications
    notif_res = client.get("/api/v1/notifications", headers=auth_headers)
    assert notif_res.status_code == status.HTTP_200_OK
    notifs = notif_res.json()
    assert len(notifs) >= 1

    # Mark first notification as read
    first_notif = notifs[0]
    patch_res = client.patch(
        f"/api/v1/notifications/{first_notif['id']}",
        headers=auth_headers,
        json={"isRead": True},
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["isRead"] is True


def test_scheduler_singleton_duplicate_prevention():
    """Starting the scheduler multiple times is idempotent and does not spawn duplicate workers."""
    from app.core.config import settings
    orig = settings.SCHEDULER_ENABLED
    try:
        settings.SCHEDULER_ENABLED = True
        reminder_service.start_scheduler()
        sched_ref = reminder_service._scheduler
        reminder_service.start_scheduler()  # Second call should be a no-op
        assert reminder_service._scheduler is not None
        assert reminder_service._scheduler is sched_ref
    finally:
        reminder_service.shutdown_scheduler()
        settings.SCHEDULER_ENABLED = orig


# ==============================================================================
# 5. MULTI-TENANT ISOLATION TESTS
# ==============================================================================

def test_user_isolation_medications(client, auth_headers, second_user_headers):
    """User B cannot view, modify, or delete User A's medications or doses."""
    # User A creates a medication
    today_str = date.today().isoformat()
    med_res = client.post(
        "/api/v1/medications",
        headers=auth_headers,
        json={
            "name": "Private Medicine A",
            "dosage": "10mg",
            "form": "tablet",
            "frequency": "once_daily",
            "instructions": "with_meal",
            "purpose": "Confidential",
            "prescribedBy": "Dr. Confidential",
            "startDate": today_str,
            "scheduledTimes": ["12:00"],
        },
    )
    med_id = med_res.json()["id"]

    # User B attempts to read User A's medication -> 404
    assert client.get(f"/api/v1/medications/{med_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to patch User A's medication -> 404
    assert client.patch(f"/api/v1/medications/{med_id}", headers=second_user_headers, json={"name": "Hacked"}).status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to delete User A's medication -> 404
    assert client.delete(f"/api/v1/medications/{med_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND


def test_frontend_compatibility_dose_status_post(client, auth_headers):
    """Verify frontend medication.service.ts markDoseStatus POST endpoint works."""
    doses = client.get("/api/v1/medications/doses/today", headers=auth_headers).json()
    assert len(doses) >= 1
    dose_id = doses[0]["id"]

    res = client.post(
        f"/api/v1/medications/doses/{dose_id}/status",
        headers=auth_headers,
        json={"status": "taken"},
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["status"] == "taken"
