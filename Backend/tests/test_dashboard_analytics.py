from datetime import date, datetime, timedelta, timezone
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
def empty_user_headers(client, seeded_db):
    """Register and authenticate a brand new user with 0 records to test empty dataset safety."""
    reg_payload = {
        "name": "Devi Prasad",
        "email": "devi.prasad@example.com",
        "phone": "+91 98888 77777",
        "age": 75,
        "gender": "Male",
        "city": "Chennai",
        "password": "SecurePassword123#",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == status.HTTP_201_CREATED
    token = reg_res.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


# ==============================================================================
# 1. DASHBOARD SUMMARY TESTS
# ==============================================================================

def test_get_dashboard_summary_seed_user(client, auth_headers):
    """Verify aggregated dashboard summary for seeded elder Demo User."""
    # Seed today's checkin and a dose
    today_str = date.today().isoformat()
    client.post(
        "/api/v1/checkins",
        headers=auth_headers,
        json={
            "checkinDate": today_str,
            "timeOfDay": "morning",
            "mood": "great",
            "sleepHours": 7.5,
            "sleepQuality": "sound",
            "energyLevel": "high",
            "painScore": 2,
            "painLocation": "Right Knee",
            "systolicBp": 128,
            "diastolicBp": 82,
            "medsTakenConfirmed": True,
            "waterGlasses": 4,
        },
    )

    res = client.get("/api/v1/dashboard/summary", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["todayDate"] == today_str
    # Today's check-in
    assert data["todayCheckIn"]["completed"] is True
    assert data["todayCheckIn"]["mood"] == "great"
    assert data["todayCheckIn"]["sleepHours"] == 7.5

    # Today's doses
    assert "total" in data["todayDoses"]
    assert "completionPercentage" in data["todayDoses"]

    # Active symptoms count
    assert data["activeSymptomsCount"] >= 0

    # 7-day weekly trend
    assert len(data["weeklyTrend"]) == 7
    first_pt = data["weeklyTrend"][0]
    assert "day" in first_pt
    assert "date" in first_pt
    assert "adherence" in first_pt
    assert "pain" in first_pt
    assert "sleep" in first_pt

    # Recent vitals
    assert data["recentVitals"] is not None
    assert data["recentVitals"]["systolicBp"] == 128
    assert data["recentVitals"]["diastolicBp"] == 82

    # Safety alert flag
    assert isinstance(data["activeSosAlert"], bool)


# ==============================================================================
# 2. ANALYTICS OVERVIEW TESTS
# ==============================================================================

def test_get_analytics_overview_periods(client, auth_headers):
    """Test overview analytics across 7d, 30d, and 90d date windows."""
    for p, expected_days in [("7d", 7), ("30d", 30), ("90d", 90)]:
        res = client.get(f"/api/v1/analytics/overview?period={p}", headers=auth_headers)
        assert res.status_code == status.HTTP_200_OK
        data = res.json()

        assert data["period"] == p
        assert data["dateRange"]["totalDays"] == expected_days
        assert len(data["adherenceTrend"]) == expected_days
        assert len(data["sleepAndPainTrend"]) == expected_days

        # Verify Recharts structure
        pt = data["adherenceTrend"][0]
        assert "day" in pt and "date" in pt and "adherence" in pt and "scheduled" in pt

        sp_pt = data["sleepAndPainTrend"][0]
        assert "day" in sp_pt and "sleep" in sp_pt and "pain" in sp_pt

        # Verify mood distribution pie chart categories
        assert len(data["moodDistribution"]) == 4
        assert {m["name"] for m in data["moodDistribution"]} == {"Great", "Good", "Neutral", "Low"}

        # Verify clinical observations
        assert len(data["clinicalObservations"]) >= 1


# ==============================================================================
# 3. SYMPTOM ANALYTICS TESTS
# ==============================================================================

def test_get_symptom_analytics(client, auth_headers):
    """Test symptom frequency, pain progression time series, and anatomical distributions."""
    res = client.get("/api/v1/analytics/symptoms?period=7d", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["period"] == "7d"
    assert data["dateRange"]["totalDays"] == 7
    assert data["totalSymptomsLogged"] >= 0
    assert len(data["painProgression"]) == 7

    # Progression point structure
    p_pt = data["painProgression"][0]
    assert "averagePain" in p_pt
    assert "maxPain" in p_pt
    assert "symptomCount" in p_pt

    # Frequency list
    assert isinstance(data["symptomFrequency"], list)
    if data["symptomFrequency"]:
        freq_item = data["symptomFrequency"][0]
        assert "symptom" in freq_item
        assert "count" in freq_item
        assert "percentage" in freq_item
        assert "averagePain" in freq_item


# ==============================================================================
# 4. MEDICATION ANALYTICS TESTS
# ==============================================================================

def test_get_medication_analytics(client, auth_headers):
    """Test daily medication adherence ratio, diurnal slot compliance, and inventory refill alerts."""
    res = client.get("/api/v1/analytics/medications?period=7d", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert data["period"] == "7d"
    assert len(data["dailyTrend"]) == 7
    assert "overallAdherencePercentage" in data
    assert "totalScheduled" in data
    assert "totalTaken" in data

    # Diurnal slots
    slots = {s["slot"] for s in data["slotBreakdown"]}
    assert slots == {"morning", "afternoon", "evening", "night"}

    # Per medication and refill alerts
    assert isinstance(data["perMedication"], list)
    assert isinstance(data["refillAlerts"], list)


# ==============================================================================
# 5. HEALTH ANALYTICS EXPORT TESTS (JSON & CSV)
# ==============================================================================

def test_export_analytics_json(client, auth_headers):
    """Test comprehensive clinical JSON export with patient demographics and daily logs."""
    res = client.get("/api/v1/analytics/export?period=7d&format=json", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()

    assert "Senior Sathi" in data["reportTitle"]
    assert data["patient"]["fullName"] == "Demo User"
    assert data["patient"]["age"] == 68
    assert len(data["dailyLogs"]) == 7
    assert "overallAdherencePercentage" in data["overviewMetrics"]
    assert "disclaimer" in data


def test_export_analytics_csv(client, auth_headers):
    """Test tabular CSV export for doctor review."""
    res = client.get("/api/v1/analytics/export?period=7d&format=csv", headers=auth_headers)
    assert res.status_code == status.HTTP_200_OK
    assert "text/csv" in res.headers["content-type"]
    assert "attachment; filename=" in res.headers["content-disposition"]

    csv_text = res.text
    assert "# Senior Sathi - Health Analytics Export" in csv_text
    assert "Demo User" in csv_text
    assert "Date,Day,CheckIn_Logged,Mood,Sleep_Hours" in csv_text


# ==============================================================================
# 6. EMPTY DATASET SAFETY & DIVISION BY ZERO GUARDS
# ==============================================================================

def test_empty_user_dataset_safety(client, empty_user_headers):
    """
    CRITICAL: Verify brand-new user with 0 check-ins, 0 doses, and 0 symptoms
    can safely access all dashboard and analytics endpoints without 500 errors or ZeroDivisionError.
    """
    # 1. Dashboard summary
    dash_res = client.get("/api/v1/dashboard/summary", headers=empty_user_headers)
    assert dash_res.status_code == status.HTTP_200_OK
    dash_data = dash_res.json()
    assert dash_data["todayCheckIn"]["completed"] is False
    assert dash_data["todayDoses"]["total"] == 0
    assert dash_data["activeSymptomsCount"] == 0
    assert len(dash_data["weeklyTrend"]) == 7
    assert dash_data["weeklyTrend"][0]["adherence"] == 100.0  # Safe default
    assert dash_data["recentVitals"] is None

    # 2. Analytics overview
    ov_res = client.get("/api/v1/analytics/overview?period=7d", headers=empty_user_headers)
    assert ov_res.status_code == status.HTTP_200_OK
    ov_data = ov_res.json()
    assert ov_data["totalDosesScheduled"] == 0
    assert ov_data["checkinCompletionRate"] == 0.0
    assert ov_data["averageSleepHours"] == 0.0
    assert ov_data["meanPainScore"] == 0.0

    # 3. Symptom analytics
    sym_res = client.get("/api/v1/analytics/symptoms?period=7d", headers=empty_user_headers)
    assert sym_res.status_code == status.HTTP_200_OK
    assert sym_res.json()["totalSymptomsLogged"] == 0

    # 4. Medication analytics
    med_res = client.get("/api/v1/analytics/medications?period=7d", headers=empty_user_headers)
    assert med_res.status_code == status.HTTP_200_OK
    assert med_res.json()["totalScheduled"] == 0

    # 5. Export JSON & CSV
    exp_res = client.get("/api/v1/analytics/export?period=7d&format=json", headers=empty_user_headers)
    assert exp_res.status_code == status.HTTP_200_OK
    assert exp_res.json()["patient"]["fullName"] == "Devi Prasad"

    exp_csv = client.get("/api/v1/analytics/export?period=7d&format=csv", headers=empty_user_headers)
    assert exp_csv.status_code == status.HTTP_200_OK


# ==============================================================================
# 7. USER ISOLATION & VALIDATION
# ==============================================================================

def test_user_isolation_analytics(client, auth_headers, empty_user_headers):
    """Verify Devi Prasad cannot see Demo User's metrics in dashboard or analytics."""
    res_a = client.get("/api/v1/dashboard/summary", headers=auth_headers).json()
    res_b = client.get("/api/v1/dashboard/summary", headers=empty_user_headers).json()

    assert res_a["todayCheckIn"]["completed"] != res_b["todayCheckIn"]["completed"] or res_b["todayCheckIn"]["completed"] is False


def test_unauthenticated_requests_blocked(client):
    """Verify protected dashboard & analytics endpoints return 401 without Bearer token."""
    assert client.get("/api/v1/dashboard/summary").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/analytics/overview").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/analytics/symptoms").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/analytics/medications").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/analytics/export").status_code == status.HTTP_401_UNAUTHORIZED


def test_invalid_parameters_validation(client, auth_headers):
    """Verify invalid period or format returns 422."""
    assert client.get("/api/v1/analytics/overview?period=14d", headers=auth_headers).status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert client.get("/api/v1/analytics/export?format=pdf", headers=auth_headers).status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

