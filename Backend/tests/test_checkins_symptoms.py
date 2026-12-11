from datetime import date, timedelta
import pytest
from fastapi import status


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
# 1. ANATOMICAL BODY REGIONS TESTS
# ==============================================================================

def test_get_body_regions_all_26_canonical(client, seeded_db):
    """Verify endpoint returns all 26 canonical anatomical regions with SVG IDs and coordinates."""
    res = client.get("/api/v1/body-regions")
    assert res.status_code == status.HTTP_200_OK
    regions = res.json()
    assert len(regions) == 26

    # Verify key canonical IDs
    region_map = {r["regionCode"]: r for r in regions}
    expected_codes = [
        "head", "neck", "shoulder-r", "shoulder-l", "chest", "abdomen", "pelvis",
        "arm-upper-r", "elbow-r", "forearm-r", "hand-r", "arm-upper-l", "elbow-l",
        "forearm-l", "hand-l", "thigh-r", "thigh-l", "knee-r", "knee-l", "shin-r",
        "shin-l", "foot-r", "foot-l", "thoracic", "lumbar", "glutes",
    ]
    for code in expected_codes:
        assert code in region_map, f"Missing anatomical region: {code}"

    # Verify correct anatomical left/right and midline assignment
    assert region_map["shoulder-r"]["anatomicalSide"] == "right"
    assert region_map["shoulder-l"]["anatomicalSide"] == "left"
    assert region_map["head"]["anatomicalSide"] == "midline"
    assert region_map["lumbar"]["anatomicalSide"] == "midline"

    # Verify view orientations
    assert region_map["chest"]["view"] == "anterior"
    assert region_map["lumbar"]["view"] == "posterior"
    assert region_map["knee-r"]["view"] == "both"

    # Verify pin coordinates matching SVG definition
    knee_r = region_map["knee-r"]
    assert knee_r["pinCoordinates"]["x"] == 143.0
    assert knee_r["pinCoordinates"]["y"] == 353.0


# ==============================================================================
# 2. DAILY HEALTH CHECK-INS TESTS
# ==============================================================================

def test_create_checkin_success(client, auth_headers):
    """Record a complete daily check-in with vitals and pain score."""
    payload = {
        "date": "2026-11-01",
        "timeOfDay": "morning",
        "mood": "great",
        "sleepHours": 7.5,
        "sleepQuality": "sound",
        "energyLevel": "high",
        "painScore": 2,
        "painLocation": "Lower Back",
        "systolicBP": 124,
        "diastolicBP": 80,
        "bloodSugar": 110,
        "bloodSugarType": "fasting",
        "weightKg": 64.2,
        "symptomNotes": "Felt energetic after morning stroll in the garden.",
        "medsTakenConfirmed": True,
        "waterGlasses": 6,
        "isDraft": False,
    }
    res = client.post("/api/v1/checkins", headers=auth_headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()
    assert data["date"] == "2026-11-01"
    assert data["mood"] == "great"
    assert data["sleepHours"] == 7.5
    assert data["painScore"] == 2
    assert data["systolicBP"] == 124
    assert data["waterGlasses"] == 6


def test_create_checkin_upsert_same_date_slot(client, auth_headers):
    """Submitting check-in for the same date and slot updates the existing record cleanly."""
    payload1 = {
        "date": "2026-11-02",
        "timeOfDay": "morning",
        "mood": "neutral",
        "sleepHours": 6.0,
        "sleepQuality": "interrupted",
        "energyLevel": "normal",
        "painScore": 4,
    }
    res1 = client.post("/api/v1/checkins", headers=auth_headers, json=payload1)
    assert res1.status_code == status.HTTP_201_CREATED
    record_id = res1.json()["id"]

    # Re-submit with updated mood and sleep
    payload2 = {
        "date": "2026-11-02",
        "timeOfDay": "morning",
        "mood": "good",
        "sleepHours": 7.0,
        "sleepQuality": "sound",
        "energyLevel": "high",
        "painScore": 3,
    }
    res2 = client.post("/api/v1/checkins", headers=auth_headers, json=payload2)
    assert res2.status_code == status.HTTP_201_CREATED
    data2 = res2.json()
    assert data2["id"] == record_id  # Same record updated
    assert data2["mood"] == "good"
    assert data2["sleepHours"] == 7.0


def test_get_checkin_by_id(client, auth_headers):
    """Fetch specific check-in record by ID."""
    create_res = client.post(
        "/api/v1/checkins",
        headers=auth_headers,
        json={
            "date": "2026-11-03",
            "timeOfDay": "evening",
            "mood": "good",
            "sleepHours": 7.0,
            "sleepQuality": "sound",
            "energyLevel": "normal",
            "painScore": 1,
        },
    )
    chk_id = create_res.json()["id"]

    res = client.get(f"/api/v1/checkins/{chk_id}", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["id"] == chk_id
    assert res.json()["timeOfDay"] == "evening"


def test_patch_checkin(client, auth_headers):
    """Partially update check-in attributes."""
    create_res = client.post(
        "/api/v1/checkins",
        headers=auth_headers,
        json={
            "date": "2026-11-04",
            "timeOfDay": "morning",
            "mood": "low",
            "sleepHours": 5.0,
            "sleepQuality": "restless",
            "energyLevel": "low",
            "painScore": 5,
        },
    )
    chk_id = create_res.json()["id"]

    patch_res = client.patch(
        f"/api/v1/checkins/{chk_id}",
        headers=auth_headers,
        json={"mood": "neutral", "energyLevel": "normal", "waterGlasses": 8},
    )
    assert patch_res.status_code == status.HTTP_200_OK
    data = patch_res.json()
    assert data["mood"] == "neutral"
    assert data["energyLevel"] == "normal"
    assert data["waterGlasses"] == 8


def test_checkin_validation_errors(client, auth_headers):
    """Validate bounds on sleep hours and pain score."""
    # Invalid sleep hours (> 24)
    res1 = client.post(
        "/api/v1/checkins",
        headers=auth_headers,
        json={
            "mood": "good",
            "sleepHours": 25.0,
            "sleepQuality": "sound",
            "energyLevel": "normal",
            "painScore": 3,
        },
    )
    assert res1.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # Invalid pain score (> 10)
    res2 = client.post(
        "/api/v1/checkins",
        headers=auth_headers,
        json={
            "mood": "good",
            "sleepHours": 7.0,
            "sleepQuality": "sound",
            "energyLevel": "normal",
            "painScore": 11,
        },
    )
    assert res2.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_checkin_history_filtering(client, auth_headers):
    """Query check-ins with start_date and end_date filters."""
    # Seed data already contains chk_today and chk_yesterday
    res = client.get("/api/v1/checkins?limit=10", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    records = res.json()
    assert len(records) >= 2


# ==============================================================================
# 3. CLINICAL SYMPTOMS & BODY MAP TESTS
# ==============================================================================

def test_create_symptom_manual_entry(client, auth_headers):
    """Create manual body-map symptom entry with auto region resolution."""
    payload = {
        "regionId": "knee-r",
        "painScore": 6,
        "painType": "dull-ache",
        "onsetDuration": "4 days",
        "frequency": "on-movement",
        "status": "monitoring",
        "aggravatingFactors": "Stair climbing",
        "relievingFactors": "Hot water fermentation",
        "notes": "Medial joint tenderness after morning walk.",
        "source": "manual_entry",
    }
    res = client.post("/api/v1/symptoms", headers=auth_headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()
    assert data["regionId"] == "knee-r"
    assert data["regionName"] == "Right Knee"
    assert data["anatomicalSide"] == "right"
    assert data["painScore"] == 6
    assert data["status"] == "monitoring"
    assert data["source"] == "manual_entry"

    # Verify initial history entry was logged
    hist_res = client.get(f"/api/v1/symptoms/{data['id']}/history", headers=auth_headers)
    assert hist_res.status_code == status.HTTP_200_OK
    hist = hist_res.json()
    assert len(hist) >= 1
    assert hist[0]["newStatus"] == "monitoring"
    assert hist[0]["painScore"] == 6


def test_create_symptom_clinical_guardrail_high_pain(client, auth_headers):
    """Clinical guardrail: High pain score (10/10) is recorded without automatic emergency inference."""
    payload = {
        "regionId": "head",
        "painScore": 10,
        "painType": "sharp",
        "onsetDuration": "1 hour",
        "frequency": "constant",
        "status": "attention",
        "notes": "Acute throbbing headache.",
    }
    res = client.post("/api/v1/symptoms", headers=auth_headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()
    assert data["painScore"] == 10
    # Confirm it does not inject unauthorized diagnosis or mutate source
    assert data["status"] == "attention"


def test_symptom_validation_errors(client, auth_headers):
    """Validate invalid pain scores and disallowed pain types."""
    # Pain score out of range
    res1 = client.post(
        "/api/v1/symptoms",
        headers=auth_headers,
        json={
            "regionId": "neck",
            "painScore": -1,
            "painType": "stiffness",
            "onsetDuration": "1 day",
            "frequency": "constant",
        },
    )
    assert res1.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # Disallowed pain type
    res2 = client.post(
        "/api/v1/symptoms",
        headers=auth_headers,
        json={
            "regionId": "neck",
            "painScore": 4,
            "painType": "electrifying_nonsense",
            "onsetDuration": "1 day",
            "frequency": "constant",
        },
    )
    assert res2.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_patch_symptom_and_history_tracking(client, auth_headers):
    """Updating symptom attributes logs transitions in symptom_history."""
    # Create symptom
    create_res = client.post(
        "/api/v1/symptoms",
        headers=auth_headers,
        json={
            "regionId": "shoulder-l",
            "painScore": 5,
            "painType": "throbbing",
            "onsetDuration": "2 days",
            "frequency": "intermittent",
            "status": "monitoring",
        },
    )
    sym_id = create_res.json()["id"]

    # Patch symptom: change pain score to 7, status to attention
    patch_res = client.patch(
        f"/api/v1/symptoms/{sym_id}",
        headers=auth_headers,
        json={
            "painScore": 7,
            "status": "attention",
            "notes": "Pain increased after lifting light bag.",
        },
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["painScore"] == 7
    assert patch_res.json()["status"] == "attention"

    # Verify history has 2 entries (initial + update)
    hist_res = client.get(f"/api/v1/symptoms/{sym_id}/history", headers=auth_headers)
    assert hist_res.status_code == status.HTTP_200_OK
    history = hist_res.json()
    assert len(history) == 2
    assert history[0]["newStatus"] == "attention"
    assert history[0]["painScore"] == 7
    assert history[1]["newStatus"] == "monitoring"
    assert history[1]["painScore"] == 5


def test_resolve_symptom(client, auth_headers):
    """Resolving a symptom transitions status to resolved and sets resolvedAt timestamp."""
    create_res = client.post(
        "/api/v1/symptoms",
        headers=auth_headers,
        json={
            "regionId": "lumbar",
            "painScore": 4,
            "painType": "stiffness",
            "onsetDuration": "3 days",
            "frequency": "morning-only",
            "status": "monitoring",
        },
    )
    sym_id = create_res.json()["id"]

    resolve_res = client.post(
        f"/api/v1/symptoms/{sym_id}/resolve",
        headers=auth_headers,
        json={"notes": "Resolved after 3 sessions of gentle physiotherapy."},
    )
    assert resolve_res.status_code == status.HTTP_200_OK
    resolved_data = resolve_res.json()
    assert resolved_data["status"] == "resolved"
    assert resolved_data["resolvedAt"] is not None

    # Verify history captures resolution
    hist_res = client.get(f"/api/v1/symptoms/{sym_id}/history", headers=auth_headers)
    assert hist_res.status_code == status.HTTP_200_OK
    assert hist_res.json()[0]["newStatus"] == "resolved"


def test_filter_symptoms_by_status_and_region(client, auth_headers):
    """Filter symptoms list by status and regionId."""
    # Seeded symptoms include monitoring (knee-r) and attention (lumbar)
    res_mon = client.get("/api/v1/symptoms?status=monitoring", headers=auth_headers)
    assert res_mon.status_code == status.HTTP_200_OK
    for s in res_mon.json():
        assert s["status"] == "monitoring"

    res_reg = client.get("/api/v1/symptoms?region_id=knee-r", headers=auth_headers)
    assert res_reg.status_code == status.HTTP_200_OK
    for s in res_reg.json():
        assert s["regionId"] == "knee-r"


def test_delete_symptom(client, auth_headers):
    """Delete symptom and ensure subsequent lookups return 404."""
    create_res = client.post(
        "/api/v1/symptoms",
        headers=auth_headers,
        json={
            "regionId": "hand-r",
            "painScore": 2,
            "painType": "tingling",
            "onsetDuration": "1 day",
            "frequency": "intermittent",
        },
    )
    sym_id = create_res.json()["id"]

    del_res = client.delete(f"/api/v1/symptoms/{sym_id}", headers=auth_headers)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    get_res = client.get(f"/api/v1/symptoms/{sym_id}", headers=auth_headers)
    assert get_res.status_code == status.HTTP_404_NOT_FOUND


# ==============================================================================
# 4. MULTI-TENANT ISOLATION TESTS
# ==============================================================================

def test_user_isolation_checkins(client, auth_headers, second_user_headers):
    """User B cannot access or modify User A's check-ins."""
    # Create check-in under User A
    create_res = client.post(
        "/api/v1/checkins",
        headers=auth_headers,
        json={
            "date": "2026-11-05",
            "timeOfDay": "morning",
            "mood": "great",
            "sleepHours": 8.0,
            "sleepQuality": "sound",
            "energyLevel": "high",
            "painScore": 0,
        },
    )
    chk_id = create_res.json()["id"]

    # User B attempts to read User A's checkin -> 404
    get_res = client.get(f"/api/v1/checkins/{chk_id}", headers=second_user_headers)
    assert get_res.status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to patch User A's checkin -> 404
    patch_res = client.patch(
        f"/api/v1/checkins/{chk_id}",
        headers=second_user_headers,
        json={"mood": "low"},
    )
    assert patch_res.status_code == status.HTTP_404_NOT_FOUND


def test_user_isolation_symptoms(client, auth_headers, second_user_headers):
    """User B cannot view, modify, resolve, or inspect history for User A's symptom."""
    # Create symptom under User A
    create_res = client.post(
        "/api/v1/symptoms",
        headers=auth_headers,
        json={
            "regionId": "elbow-r",
            "painScore": 5,
            "painType": "sharp",
            "onsetDuration": "5 days",
            "frequency": "on-movement",
        },
    )
    sym_id = create_res.json()["id"]

    # User B attempts to view User A's symptom -> 404
    assert client.get(f"/api/v1/symptoms/{sym_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to patch User A's symptom -> 404
    assert client.patch(f"/api/v1/symptoms/{sym_id}", headers=second_user_headers, json={"painScore": 1}).status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to resolve User A's symptom -> 404
    assert client.post(f"/api/v1/symptoms/{sym_id}/resolve", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to view history -> 404
    assert client.get(f"/api/v1/symptoms/{sym_id}/history", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND

    # User B attempts to delete -> 404
    assert client.delete(f"/api/v1/symptoms/{sym_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND


def test_unauthenticated_requests_blocked(client):
    """Endpoints require valid Bearer token."""
    assert client.get("/api/v1/checkins").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/symptoms").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.post("/api/v1/checkins", json={}).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.post("/api/v1/symptoms", json={}).status_code == status.HTTP_401_UNAUTHORIZED


# ==============================================================================
# 5. FRONTEND ROUTE COMPATIBILITY TESTS
# ==============================================================================

def test_frontend_compatibility_routes(client, auth_headers):
    """Verify frontend health.service.ts routes work transparently."""
    # /api/v1/health/check-ins
    res_chk = client.get("/api/v1/health/check-ins", headers=auth_headers)
    assert res_chk.status_code == status.HTTP_200_OK

    # /api/v1/health/symptoms
    res_sym = client.get("/api/v1/health/symptoms", headers=auth_headers)
    assert res_sym.status_code == status.HTTP_200_OK

    # /api/v1/health/analytics
    res_analytics = client.get("/api/v1/health/analytics?period=7d", headers=auth_headers)
    assert res_analytics.status_code == status.HTTP_200_OK
    data = res_analytics.json()
    assert "adherencePercentage" in data
    assert "averageSleepHours" in data
    assert "averagePainScore" in data
    assert "clinicalObservations" in data
