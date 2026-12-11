from fastapi import status
from app.core.database import check_db_connectivity, Base
from app.models import (
    User,
    Profile,
    Conversation,
    Message,
    CheckIn,
    BodyRegion,
    Symptom,
    SymptomHistory,
    Medication,
    Schedule,
    Dose,
    Report,
    ReportObservation,
    Appointment,
    EmergencyContact,
    SOSEvent,
    Reminder,
    Notification,
    AuditLog,
)


def test_root_endpoint(client):
    """GET / returns service metadata and links to both health endpoints."""
    response = client.get("/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["app"] == "Senior Sathi API"
    assert data["docsUrl"] == "/docs"
    assert data["healthEndpoint"] == "/health"
    assert data["apiV1HealthEndpoint"] == "/api/v1/health"


def test_quick_health_endpoint(client):
    """GET /health returns liveness status and timestamp."""
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_api_v1_health_endpoint(client):
    """GET /api/v1/health returns deep system health with database connectivity details."""
    response = client.get("/api/v1/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert data["app"] == "Senior Sathi API"
    assert "version" in data
    assert "environment" in data
    assert "database" in data
    assert data["database"]["connected"] is True
    assert data["database"]["dialect"] in ("sqlite", "postgresql")
    assert data["database"]["latencyMs"] >= 0.0


def test_cors_headers_configuration(client):
    """OPTIONS request from approved origin returns CORS headers."""
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_database_connectivity_helper():
    """Direct database connectivity helper verifies active engine connection."""
    info = check_db_connectivity()
    assert info["connected"] is True
    assert info["error"] is None
    assert isinstance(info["latencyMs"], float)


def test_all_19_normalized_tables_mapped():
    """Verify all 19 required database tables are declared in SQLAlchemy metadata."""
    expected_tables = {
        "users",
        "profiles",
        "conversations",
        "messages",
        "check_ins",
        "body_regions",
        "symptoms",
        "symptom_history",
        "medications",
        "schedules",
        "doses",
        "reports",
        "report_observations",
        "appointments",
        "emergency_contacts",
        "sos_events",
        "reminders",
        "notifications",
        "audit_logs",
    }
    registered_tables = set(Base.metadata.tables.keys())
    missing_tables = expected_tables - registered_tables
    assert not missing_tables, f"Missing required tables in metadata: {missing_tables}"
    assert len(expected_tables.intersection(registered_tables)) == 19


def test_seed_data_integrity(seeded_db):
    """Verify development seed data populates essential baseline records."""
    user = seeded_db.query(User).filter(User.email == "senior@example.com").first()
    assert user is not None
    assert user.role == "patient"
    assert user.is_active is True

    profile = seeded_db.query(Profile).filter(Profile.user_id == user.id).first()
    assert profile is not None
    assert profile.full_name == "Demo User"
    assert profile.primary_caregiver_name == "Caregiver Example"
    assert profile.primary_doctor_name == "Dr. Example"

    regions_count = seeded_db.query(BodyRegion).count()
    assert regions_count >= 12

    meds_count = seeded_db.query(Medication).filter(Medication.user_id == user.id).count()
    assert meds_count >= 1

    contacts_count = seeded_db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id).count()
    assert contacts_count >= 1

    audit_count = seeded_db.query(AuditLog).filter(AuditLog.user_id == user.id).count()
    assert audit_count >= 1

