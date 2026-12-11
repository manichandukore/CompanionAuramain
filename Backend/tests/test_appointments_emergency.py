from datetime import datetime, timezone, timedelta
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
# 1. DOCTOR APPOINTMENTS TESTS
# ==============================================================================

def test_create_appointment_and_verify_response_shapes(client, auth_headers):
    """Create appointment with full details; verify camelCase keys and frontend interface aliases."""
    future_time = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0)
    payload = {
        "doctorName": "Dr. Sunita Rao",
        "specialty": "Cardiology",
        "clinicHospital": "Fortis Hospital, Bannerghatta",
        "dateTime": future_time.isoformat(),
        "type": "in_person",
        "status": "upcoming",
        "purpose": "Routine cardiac quarterly evaluation and BP check",
        "followUpReminder": True,
        "notes": "Bring previous ECG reports and current medication list.",
        "prescriptionsProvided": ["Telmisartan 40mg", "Amlodipine 5mg"],
    }
    res = client.post("/api/v1/appointments", headers=auth_headers, json=payload)
    assert res.status_code == status.HTTP_201_CREATED
    data = res.json()

    assert data["id"] is not None
    assert data["doctorName"] == "Dr. Sunita Rao"
    assert data["doctor"] == "Dr. Sunita Rao"
    assert data["clinicHospital"] == "Fortis Hospital, Bannerghatta"
    assert data["location"] == "Fortis Hospital, Bannerghatta"
    assert data["type"] == "in_person"
    assert data["appointmentType"] == "in_person"
    assert data["status"] == "upcoming"
    assert data["followUpReminder"] is True
    assert len(data["prescriptionsProvided"]) == 2

    # Verify follow-up reminder and in-app notification were created
    rem_res = client.get("/api/v1/reminders", headers=auth_headers)
    assert rem_res.status_code == status.HTTP_200_OK
    rems = rem_res.json()
    assert any("Dr. Sunita Rao" in r["title"] for r in rems)

    notif_res = client.get("/api/v1/notifications", headers=auth_headers)
    assert notif_res.status_code == status.HTTP_200_OK
    notifs = notif_res.json()
    assert any("Dr. Sunita Rao" in n["title"] for n in notifs)


def test_list_and_filter_appointments(client, auth_headers):
    """Test appointment listing and status/date range filtering."""
    base_time = datetime.now(timezone.utc).replace(microsecond=0)

    # Create 1 upcoming and 1 completed appointment
    client.post(
        "/api/v1/appointments",
        headers=auth_headers,
        json={
            "doctor": "Dr. A. K. Sen",
            "specialty": "Orthopedics",
            "location": "Max Super Speciality",
            "dateTime": (base_time + timedelta(days=2)).isoformat(),
            "type": "in_person",
            "status": "upcoming",
            "purpose": "Knee arthritis assessment",
        },
    )
    client.post(
        "/api/v1/appointments",
        headers=auth_headers,
        json={
            "doctor": "Dr. B. Roy",
            "specialty": "Ophthalmology",
            "location": "Eye Care Clinic",
            "dateTime": (base_time - timedelta(days=5)).isoformat(),
            "type": "in_person",
            "status": "completed",
            "purpose": "Cataract follow-up",
        },
    )

    # List all
    all_res = client.get("/api/v1/appointments", headers=auth_headers)
    assert all_res.status_code == status.HTTP_200_OK
    all_data = all_res.json()
    assert len(all_data) >= 2

    # Filter upcoming
    up_res = client.get("/api/v1/appointments?status=upcoming", headers=auth_headers)
    assert up_res.status_code == status.HTTP_200_OK
    up_data = up_res.json()
    assert all(a["status"] == "upcoming" for a in up_data)

    # Filter completed
    comp_res = client.get("/api/v1/appointments?status=completed", headers=auth_headers)
    assert comp_res.status_code == status.HTTP_200_OK
    comp_data = comp_res.json()
    assert all(a["status"] == "completed" for a in comp_data)


def test_update_and_delete_appointment(client, auth_headers):
    """Test updating appointment status and notes, then deleting."""
    future_time = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
    create_res = client.post(
        "/api/v1/appointments",
        headers=auth_headers,
        json={
            "doctor": "Dr. Neha Gupta",
            "specialty": "Neurology",
            "location": "Apollo Hospital",
            "dateTime": future_time,
            "status": "upcoming",
            "purpose": "Tremor evaluation",
        },
    )
    apt_id = create_res.json()["id"]

    # PATCH appointment
    patch_res = client.patch(
        f"/api/v1/appointments/{apt_id}",
        headers=auth_headers,
        json={"status": "completed", "notes": "Prescribed physiotherapy twice weekly."},
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["status"] == "completed"
    assert "physiotherapy" in patch_res.json()["notes"]

    # GET single appointment
    get_res = client.get(f"/api/v1/appointments/{apt_id}", headers=auth_headers)
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["id"] == apt_id

    # DELETE appointment
    del_res = client.delete(f"/api/v1/appointments/{apt_id}", headers=auth_headers)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT

    # Verify deleted
    get_after = client.get(f"/api/v1/appointments/{apt_id}", headers=auth_headers)
    assert get_after.status_code == status.HTTP_404_NOT_FOUND


def test_appointment_user_isolation(client, auth_headers, second_user_headers):
    """Verify User B cannot access, modify, or delete User A's appointments."""
    res = client.post(
        "/api/v1/appointments",
        headers=auth_headers,
        json={
            "doctor": "Dr. Confidential",
            "specialty": "Oncology",
            "location": "City Cancer Center",
            "dateTime": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
            "status": "upcoming",
            "purpose": "Biopsy review",
        },
    )
    apt_id = res.json()["id"]

    # User B attempts access
    assert client.get(f"/api/v1/appointments/{apt_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND
    assert client.patch(f"/api/v1/appointments/{apt_id}", headers=second_user_headers, json={"status": "cancelled"}).status_code == status.HTTP_404_NOT_FOUND
    assert client.delete(f"/api/v1/appointments/{apt_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND

    # User B list does not contain User A's appointment
    user2_list = client.get("/api/v1/appointments", headers=second_user_headers).json()
    assert not any(a["id"] == apt_id for a in user2_list)


# ==============================================================================
# 2. EMERGENCY CONTACTS & PRIMARY MUTEX TESTS
# ==============================================================================

def test_emergency_contact_crud_and_primary_mutex(client, auth_headers):
    """
    Test emergency contact creation, phone validation, and the primary contact mutex rule:
    Only one contact may be primary at a time. Designating a new primary unsets prior primary.
    """
    # 1. Create first contact (Caregiver Example, Son, primary)
    c1_res = client.post(
        "/api/v1/emergency-contacts",
        headers=auth_headers,
        json={
            "name": "Caregiver Example",
            "relationship": "Son",
            "phone": "+91 98765 43210",
            "altPhone": "+91 98765 43211",
            "isPrimary": True,
            "address": "Indiranagar, Bangalore",
            "canReceiveSOS": True,
            "whatsappEnabled": True,
        },
    )
    assert c1_res.status_code == status.HTTP_201_CREATED
    c1 = c1_res.json()
    assert c1["name"] == "Caregiver Example"
    assert c1["relationship"] == "Son"
    assert c1["isPrimary"] is True
    c1_id = c1["id"]

    # 2. Create second contact (Dr. Ashok Mehta, Family Doctor, marked isPrimary=True)
    c2_res = client.post(
        "/api/v1/emergency-contacts",
        headers=auth_headers,
        json={
            "name": "Dr. Ashok Mehta",
            "relationship": "Family Doctor",
            "phone": "+91 98111 22233",
            "isPrimary": True,
            "address": "Koramangala, Bangalore",
        },
    )
    assert c2_res.status_code == status.HTTP_201_CREATED
    c2 = c2_res.json()
    assert c2["isPrimary"] is True
    c2_id = c2["id"]

    # 3. Verify Contact 1 is no longer primary (mutex check)
    c1_refetched = client.get(f"/api/v1/emergency-contacts/{c1_id}", headers=auth_headers).json()
    assert c1_refetched["isPrimary"] is False, "Contact 1 must have isPrimary automatically toggled to False"

    # 4. Patch Contact 1 back to primary
    patch_res = client.patch(
        f"/api/v1/emergency-contacts/{c1_id}",
        headers=auth_headers,
        json={"isPrimary": True},
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["isPrimary"] is True

    # 5. Verify Contact 2 is no longer primary
    c2_refetched = client.get(f"/api/v1/emergency-contacts/{c2_id}", headers=auth_headers).json()
    assert c2_refetched["isPrimary"] is False, "Contact 2 must have isPrimary automatically toggled to False"

    # 6. Delete Contact 2
    del_res = client.delete(f"/api/v1/emergency-contacts/{c2_id}", headers=auth_headers)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT
    assert client.get(f"/api/v1/emergency-contacts/{c2_id}", headers=auth_headers).status_code == status.HTTP_404_NOT_FOUND


def test_emergency_contact_frontend_alias_routes(client, auth_headers):
    """Verify frontend compatibility endpoints: /api/v1/emergency/contacts."""
    add_res = client.post(
        "/api/v1/emergency/contacts",
        headers=auth_headers,
        json={
            "name": "Meera Patel",
            "relationship": "Daughter",
            "phone": "+91 99000 88776",
            "isPrimary": False,
        },
    )
    assert add_res.status_code == status.HTTP_201_CREATED
    contact_id = add_res.json()["id"]

    # List via alias
    list_res = client.get("/api/v1/emergency/contacts", headers=auth_headers)
    assert list_res.status_code == status.HTTP_200_OK
    assert any(c["id"] == contact_id for c in list_res.json())

    # Update via alias
    patch_res = client.patch(
        f"/api/v1/emergency/contacts/{contact_id}",
        headers=auth_headers,
        json={"phone": "+91 99000 99999"},
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["phone"] == "+91 99000 99999"

    # Delete via alias
    del_res = client.delete(f"/api/v1/emergency/contacts/{contact_id}", headers=auth_headers)
    assert del_res.status_code == status.HTTP_204_NO_CONTENT


# ==============================================================================
# 3. MANUAL SOS EVENT LOGGING & CLINICAL GUARDRAILS
# ==============================================================================

def test_manual_sos_logging_and_strict_safety_guardrails(client, auth_headers):
    """
    CRITICAL CLINICAL SAFETY GUARDRAIL:
    1. Manual SOS creates an in-app local event record ONLY.
    2. Never claims automated SMS, WhatsApp, or phone calls were placed.
    3. notifiedContacts must be empty ([]).
    4. Deterministic guidance with 112, 102/108, 14567 hotlines and red flags is provided.
    5. Urgent in-app notification is logged.
    """
    sos_res = client.post(
        "/api/v1/sos-events",
        headers=auth_headers,
        json={"notes": "Severe chest tightness and sudden dizziness", "status": "active"},
    )
    assert sos_res.status_code == status.HTTP_201_CREATED
    data = sos_res.json()

    assert data["id"] is not None
    assert data["status"] == "active"
    # Mandatory: Zero automated external dispatch claimed
    assert data["notifiedContacts"] == [], "Must not claim external caregivers were notified"
    assert "NOTICE: Local record only" in data["notes"]
    assert "Senior Sathi ₹8,500 package does NOT dispatch" in data["notes"]

    # Guidance verification
    guidance = data["guidance"]
    assert guidance is not None
    assert "112" in [h["number"] for h in guidance["nationalHotlines"]]
    assert any("Ambulance" in h["name"] for h in guidance["nationalHotlines"])
    assert any("Senior Citizen" in h["name"] for h in guidance["nationalHotlines"])
    assert len(guidance["redFlagSymptoms"]) >= 4
    assert len(guidance["immediateSteps"]) >= 3
    assert "DOES NOT automatically dispatch ambulances" in guidance["warning"]

    # Verify urgent notification was logged
    notif_res = client.get("/api/v1/notifications", headers=auth_headers)
    assert notif_res.status_code == status.HTTP_200_OK
    sos_notifs = [n for n in notif_res.json() if n["category"] == "sos"]
    assert len(sos_notifs) >= 1
    assert sos_notifs[0]["priority"] == "urgent"


def test_manual_sos_frontend_alias_and_event_resolution(client, auth_headers):
    """Test frontend aliases: POST /api/v1/emergency/sos, GET /api/v1/emergency/events, POST .../resolve."""
    sos_res = client.post(
        "/api/v1/emergency/sos",
        headers=auth_headers,
        json={"notes": "Fell in the living room, feeling disoriented"},
    )
    assert sos_res.status_code == status.HTTP_201_CREATED
    event_id = sos_res.json()["id"]

    # List events via alias
    list_res = client.get("/api/v1/emergency/events", headers=auth_headers)
    assert list_res.status_code == status.HTTP_200_OK
    assert any(e["id"] == event_id for e in list_res.json())

    # Resolve event
    resolve_res = client.post(
        f"/api/v1/emergency/events/{event_id}/resolve",
        headers=auth_headers,
        json={"notes": "Caregiver arrived, examined by local nurse, vitals stable."},
    )
    assert resolve_res.status_code == status.HTTP_200_OK
    resolved_data = resolve_res.json()
    assert resolved_data["status"] == "resolved"
    assert resolved_data["resolvedAt"] is not None
    assert "vitals stable" in resolved_data["notes"]


def test_deterministic_emergency_guidance_endpoints(client):
    """Test unauthenticated public access to deterministic emergency guidance."""
    for path in ["/api/v1/emergency-guidance", "/api/v1/emergency/guidance"]:
        res = client.get(path)
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert "EMERGENCY PROTOCOL" in data["headline"]
        assert len(data["nationalHotlines"]) >= 3
        assert len(data["redFlagSymptoms"]) >= 4


def test_emergency_contacts_and_sos_user_isolation(client, auth_headers, second_user_headers):
    """Verify User B cannot access User A's emergency contacts or SOS events."""
    # User A creates contact and SOS
    c_res = client.post(
        "/api/v1/emergency-contacts",
        headers=auth_headers,
        json={"name": "A Secret Contact", "relationship": "Private Nurse", "phone": "+91 91234 56789"},
    )
    c_id = c_res.json()["id"]

    sos_res = client.post("/api/v1/sos-events", headers=auth_headers, json={"notes": "User A private SOS"})
    sos_id = sos_res.json()["id"]

    # User B cannot see or manipulate User A's records
    assert client.get(f"/api/v1/emergency-contacts/{c_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND
    assert client.delete(f"/api/v1/emergency-contacts/{c_id}", headers=second_user_headers).status_code == status.HTTP_404_NOT_FOUND
    assert client.post(f"/api/v1/sos-events/{sos_id}/resolve", headers=second_user_headers, json={}).status_code == status.HTTP_404_NOT_FOUND

    # User B list is isolated
    b_contacts = client.get("/api/v1/emergency-contacts", headers=second_user_headers).json()
    assert not any(c["id"] == c_id for c in b_contacts)


def test_unauthenticated_requests_blocked(client):
    """Verify protected endpoints reject unauthenticated requests with 401."""
    assert client.get("/api/v1/appointments").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.post("/api/v1/appointments", json={}).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/emergency-contacts").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.post("/api/v1/emergency-contacts", json={}).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get("/api/v1/sos-events").status_code == status.HTTP_401_UNAUTHORIZED
    assert client.post("/api/v1/sos-events", json={}).status_code == status.HTTP_401_UNAUTHORIZED


def test_validation_errors(client, auth_headers):
    """Verify input validation catches bad inputs."""
    # Invalid phone number (less than 5 chars)
    bad_contact = client.post(
        "/api/v1/emergency-contacts",
        headers=auth_headers,
        json={"name": "Test", "relationship": "Friend", "phone": "12"},
    )
    assert bad_contact.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # Missing required appointment fields
    bad_apt = client.post(
        "/api/v1/appointments",
        headers=auth_headers,
        json={"doctor": "Dr. Only"},
    )
    assert bad_apt.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

