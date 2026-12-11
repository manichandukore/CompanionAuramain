"""
Live verification script for Senior Sathi Batch 7:
Doctor Appointments, Emergency Contacts, and Manual SOS Event Logging.
"""
from datetime import datetime, timezone, timedelta
import json
import sys
import os

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.main import app

def run_verification():
    client = TestClient(app)
    print("=" * 80)
    print("SENIOR SATHI - BATCH 7: APPOINTMENTS & EMERGENCY VERIFICATION")
    print("=" * 80)

    # 1. Login as seed elder user
    print("\n[Step 1] Authenticating seed elder user (Demo User)...")
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token = login_res.json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}
    print("✓ Successfully authenticated. Bearer token acquired.")

    # 2. Verify deterministic emergency guidance
    print("\n[Step 2] Testing deterministic emergency guidance (independent of LLM)...")
    guide_res = client.get("/api/v1/emergency-guidance")
    assert guide_res.status_code == 200, f"Guidance failed: {guide_res.text}"
    guide_data = guide_res.json()
    print(f"✓ Headline: {guide_data['headline']}")
    print(f"✓ Warning: {guide_data['warning']}")
    print(f"✓ Hotlines ({len(guide_data['nationalHotlines'])}):")
    for h in guide_data["nationalHotlines"]:
        print(f"    - {h['name']}: {h['number']} ({h['description']})")
    assert any("112" in h["number"] for h in guide_data["nationalHotlines"])

    # 3. Create Primary Emergency Contact 1
    print("\n[Step 3] Creating Emergency Contact 1 (Caregiver Example, Son, Primary)...")
    c1_res = client.post(
        "/api/v1/emergency-contacts",
        headers=headers,
        json={
            "name": "Caregiver Example",
            "relationship": "Son",
            "phone": "+91 98765 43210",
            "altPhone": "+91 98765 43211",
            "isPrimary": True,
            "address": "Indiranagar 12th Main, Bangalore",
            "canReceiveSOS": True,
            "whatsappEnabled": True,
        },
    )
    assert c1_res.status_code == 201, f"Create contact 1 failed: {c1_res.text}"
    c1 = c1_res.json()
    c1_id = c1["id"]
    print(f"✓ Created Contact 1: {c1['name']} ({c1['relationship']}) - Primary: {c1['isPrimary']}")
    assert c1["isPrimary"] is True

    # 4. Create Contact 2 as Primary and verify Mutex
    print("\n[Step 4] Creating Emergency Contact 2 (Dr. K. S. Verma, Primary) to test Primary Mutex...")
    c2_res = client.post(
        "/api/v1/emergency-contacts",
        headers=headers,
        json={
            "name": "Dr. K. S. Verma",
            "relationship": "Cardiologist",
            "phone": "+91 98111 22233",
            "isPrimary": True,
            "address": "Fortis Hospital, Bangalore",
        },
    )
    assert c2_res.status_code == 201, f"Create contact 2 failed: {c2_res.text}"
    c2 = c2_res.json()
    c2_id = c2["id"]
    print(f"✓ Created Contact 2: {c2['name']} - Primary: {c2['isPrimary']}")
    assert c2["isPrimary"] is True

    # Check Contact 1 is no longer primary
    c1_check = client.get(f"/api/v1/emergency-contacts/{c1_id}", headers=headers).json()
    print(f"✓ Primary Mutex Verified: Contact 1 ({c1_check['name']}) isPrimary is now: {c1_check['isPrimary']}")
    assert c1_check["isPrimary"] is False

    # 5. Flip Primary back to Contact 1
    print("\n[Step 5] Patching Contact 1 back to Primary...")
    patch_c1 = client.patch(f"/api/v1/emergency-contacts/{c1_id}", headers=headers, json={"isPrimary": True})
    assert patch_c1.status_code == 200
    c2_check = client.get(f"/api/v1/emergency-contacts/{c2_id}", headers=headers).json()
    print(f"✓ Mutex Re-verified: Contact 2 isPrimary is now: {c2_check['isPrimary']}")
    assert c2_check["isPrimary"] is False

    # 6. Trigger Manual SOS Event
    print("\n[Step 6] Triggering manual SOS event and verifying strict clinical guardrails...")
    sos_res = client.post(
        "/api/v1/sos-events",
        headers=headers,
        json={"notes": "Severe chest heaviness and palpitations while resting in bedroom"},
    )
    assert sos_res.status_code == 201, f"SOS trigger failed: {sos_res.text}"
    sos_data = sos_res.json()
    print(f"✓ SOS Event Created ID: {sos_data['id']}")
    print(f"✓ Status: {sos_data['status']}")
    print(f"✓ Notified Contacts: {sos_data['notifiedContacts']} (Strict Guardrail: Zero external dispatch claimed)")
    assert sos_data["notifiedContacts"] == [], "Must not claim external dispatch"
    print(f"✓ Notes logged: {sos_data['notes']}")
    assert "Senior Sathi ₹8,500 package does NOT dispatch" in sos_data["notes"]
    print(f"✓ Emergency Guidance Included: {sos_data['guidance']['headline']}")
    sos_id = sos_data["id"]

    # Verify urgent in-app notification
    notif_res = client.get("/api/v1/notifications", headers=headers)
    assert notif_res.status_code == 200
    sos_notifs = [n for n in notif_res.json() if n["category"] == "sos"]
    print(f"✓ Urgent in-app notification verified: {sos_notifs[0]['title']} (Priority: {sos_notifs[0]['priority']})")

    # 7. List and Resolve SOS Event
    print("\n[Step 7] Listing and resolving SOS event via frontend alias...")
    list_sos = client.get("/api/v1/emergency/events", headers=headers)
    assert list_sos.status_code == 200
    print(f"✓ Found {len(list_sos.json())} SOS events in history.")

    resolve_res = client.post(
        f"/api/v1/emergency/events/{sos_id}/resolve",
        headers=headers,
        json={"notes": "Caregiver attended. BP measured 130/80. Resting comfortably."},
    )
    assert resolve_res.status_code == 200
    print(f"✓ SOS Event Resolved: status={resolve_res.json()['status']}, resolvedAt={resolve_res.json()['resolvedAt']}")

    # 8. Create Doctor Appointment
    print("\n[Step 8] Scheduling Doctor Appointment...")
    apt_time = (datetime.now(timezone.utc) + timedelta(days=5)).replace(microsecond=0)
    apt_res = client.post(
        "/api/v1/appointments",
        headers=headers,
        json={
            "doctorName": "Dr. Sunita Rao",
            "specialty": "Cardiology",
            "clinicHospital": "Fortis Hospital, Bannerghatta",
            "dateTime": apt_time.isoformat(),
            "type": "in_person",
            "status": "upcoming",
            "purpose": "Quarterly cardiology consultation and Holter monitor review",
            "followUpReminder": True,
            "notes": "Bring previous ECG and blood panel reports.",
            "prescriptionsProvided": ["Telmisartan 40mg", "Metoprolol 25mg"],
        },
    )
    assert apt_res.status_code == 201, f"Appointment creation failed: {apt_res.text}"
    apt = apt_res.json()
    apt_id = apt["id"]
    print(f"✓ Appointment Scheduled ID: {apt_id}")
    print(f"✓ Doctor Name: {apt['doctorName']} (alias: {apt['doctor']})")
    print(f"✓ Clinic/Hospital: {apt['clinicHospital']} (alias: {apt['location']})")
    print(f"✓ Type: {apt['appointmentType']} (alias: {apt['type']})")
    print(f"✓ Status: {apt['status']}")
    print(f"✓ Date/Time: {apt['dateTime']}")
    print(f"✓ Prescriptions: {apt['prescriptionsProvided']}")

    # 9. Update Appointment
    print("\n[Step 9] Updating appointment status to completed with consultation notes...")
    update_res = client.patch(
        f"/api/v1/appointments/{apt_id}",
        headers=headers,
        json={
            "status": "completed",
            "notes": "Consultation completed. ECG stable. Continue current dosages.",
        },
    )
    assert update_res.status_code == 200
    print(f"✓ Appointment updated: status={update_res.json()['status']}")

    # 10. Filter Appointments
    print("\n[Step 10] Filtering appointments by status=completed...")
    filt_res = client.get("/api/v1/appointments?status=completed", headers=headers)
    assert filt_res.status_code == 200
    assert any(a["id"] == apt_id for a in filt_res.json())
    print(f"✓ Filter returned {len(filt_res.json())} completed appointments.")

    # 11. Delete Appointment and Cleanup
    print("\n[Step 11] Deleting appointment record and testing 404...")
    del_res = client.delete(f"/api/v1/appointments/{apt_id}", headers=headers)
    assert del_res.status_code == 204
    get_del = client.get(f"/api/v1/appointments/{apt_id}", headers=headers)
    assert get_del.status_code == 404
    print("✓ Appointment successfully deleted. Subsequent GET correctly returns 404.")

    # Cleanup created emergency contacts
    client.delete(f"/api/v1/emergency-contacts/{c1_id}", headers=headers)
    client.delete(f"/api/v1/emergency-contacts/{c2_id}", headers=headers)
    print("✓ Test emergency contacts cleaned up.")

    print("\n" + "=" * 80)
    print("ALL 11 BATCH 7 VERIFICATION STEPS PASSED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_verification()

