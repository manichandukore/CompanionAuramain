"""
Live verification script for Senior Sathi Check-Ins & Symptoms APIs.
Exercises all Batch 3 endpoints and prints actual payloads and status codes.
"""
import sys
import os
import json

# Ensure backend root is on Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.core.seed import seed_development_data

def run_verification():
    print("=" * 70)
    print("SENIOR SATHI BACKEND - BATCH 3 LIVE VERIFICATION")
    print("=" * 70)

    db = SessionLocal()
    seed_development_data(db)
    db.close()

    client = TestClient(app)
    results = []

    # Authenticate seed user Demo User
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token = login_res.json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. GET /api/v1/body-regions
    print("\n1. Testing GET /api/v1/body-regions")
    r = client.get("/api/v1/body-regions")
    print(f"Status: {r.status_code}")
    regions = r.json()
    print(f"Total Regions Returned: {len(regions)}")
    knee_r = next((reg for reg in regions if reg["regionCode"] == "knee-r"), None)
    print(f"Sample Region (Right Knee): {json.dumps(knee_r, indent=2)}")
    assert r.status_code == 200 and len(regions) == 26
    results.append(("GET /api/v1/body-regions", r.status_code, f"{len(regions)} Regions Returned"))

    # 2. POST /api/v1/checkins
    print("\n2. Testing POST /api/v1/checkins")
    chk_payload = {
        "date": "2026-11-07",
        "timeOfDay": "morning",
        "mood": "good",
        "sleepHours": 7.5,
        "sleepQuality": "sound",
        "energyLevel": "normal",
        "painScore": 3,
        "painLocation": "Right Knee",
        "systolicBP": 126,
        "diastolicBP": 82,
        "bloodSugar": 114,
        "bloodSugarType": "fasting",
        "weightKg": 64.5,
        "symptomNotes": "Morning walk completed; mild joint stiffness relieved by warm bath.",
        "medsTakenConfirmed": True,
        "waterGlasses": 6,
        "isDraft": False,
    }
    r = client.post("/api/v1/checkins", headers=headers, json=chk_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 201
    chk_id = r.json()["id"]
    results.append(("POST /api/v1/checkins", r.status_code, "Created"))

    # 3. GET /api/v1/checkins
    print("\n3. Testing GET /api/v1/checkins")
    r = client.get("/api/v1/checkins?limit=5", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Total Check-ins: {len(r.json())}")
    assert r.status_code == 200 and len(r.json()) >= 1
    results.append(("GET /api/v1/checkins", r.status_code, f"{len(r.json())} Records"))

    # 4. GET /api/v1/checkins/{id}
    print(f"\n4. Testing GET /api/v1/checkins/{chk_id}")
    r = client.get(f"/api/v1/checkins/{chk_id}", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append((f"GET /api/v1/checkins/{{id}}", r.status_code, "OK"))

    # 5. PATCH /api/v1/checkins/{id}
    print(f"\n5. Testing PATCH /api/v1/checkins/{chk_id}")
    patch_payload = {
        "mood": "great",
        "waterGlasses": 8,
        "symptomNotes": "Knee feeling significantly better after warm compress.",
    }
    r = client.patch(f"/api/v1/checkins/{chk_id}", headers=headers, json=patch_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append((f"PATCH /api/v1/checkins/{{id}}", r.status_code, "OK"))

    # 6. POST /api/v1/symptoms
    print("\n6. Testing POST /api/v1/symptoms")
    sym_payload = {
        "regionId": "shoulder-r",
        "painScore": 5,
        "painType": "dull-ache",
        "onsetDuration": "2 days",
        "frequency": "on-movement",
        "status": "monitoring",
        "aggravatingFactors": "Reaching high kitchen shelf",
        "relievingFactors": "Rest and heating pad",
        "notes": "Mild deltoid soreness on abduction.",
        "source": "manual_entry",
        "verifiedByPatient": True,
    }
    r = client.post("/api/v1/symptoms", headers=headers, json=sym_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 201
    sym_id = r.json()["id"]
    results.append(("POST /api/v1/symptoms", r.status_code, "Created"))

    # 7. GET /api/v1/symptoms
    print("\n7. Testing GET /api/v1/symptoms")
    r = client.get("/api/v1/symptoms", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Total Active/Historical Symptoms: {len(r.json())}")
    assert r.status_code == 200 and len(r.json()) >= 1
    results.append(("GET /api/v1/symptoms", r.status_code, f"{len(r.json())} Symptoms"))

    # 8. GET /api/v1/symptoms/{id}
    print(f"\n8. Testing GET /api/v1/symptoms/{sym_id}")
    r = client.get(f"/api/v1/symptoms/{sym_id}", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append((f"GET /api/v1/symptoms/{{id}}", r.status_code, "OK"))

    # 9. PATCH /api/v1/symptoms/{id}
    print(f"\n9. Testing PATCH /api/v1/symptoms/{sym_id}")
    r = client.patch(
        f"/api/v1/symptoms/{sym_id}",
        headers=headers,
        json={"painScore": 7, "status": "attention", "notes": "Shoulder ache increased after morning gardening."},
    )
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append((f"PATCH /api/v1/symptoms/{{id}}", r.status_code, "OK"))

    # 10. POST /api/v1/symptoms/{id}/resolve
    print(f"\n10. Testing POST /api/v1/symptoms/{sym_id}/resolve")
    r = client.post(
        f"/api/v1/symptoms/{sym_id}/resolve",
        headers=headers,
        json={"notes": "Pain fully resolved after 3 days of rest and anti-inflammatory balm."},
    )
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append((f"POST /api/v1/symptoms/{{id}}/resolve", r.status_code, "OK"))

    # 11. GET /api/v1/symptoms/{id}/history
    print(f"\n11. Testing GET /api/v1/symptoms/{sym_id}/history")
    r = client.get(f"/api/v1/symptoms/{sym_id}/history", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append((f"GET /api/v1/symptoms/{{id}}/history", r.status_code, f"{len(r.json())} History Transitions"))

    # 12. GET /api/v1/health/analytics?period=7d
    print("\n12. Testing GET /api/v1/health/analytics (Wellness Summary)")
    r = client.get("/api/v1/health/analytics?period=7d", headers=headers)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("GET /api/v1/health/analytics", r.status_code, "OK"))

    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY:")
    for ep, status_code, label in results:
        print(f"  {ep:<38} -> HTTP {status_code} ({label})")
    print("=" * 70)
    print("ALL BATCH 3 ENDPOINTS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    run_verification()

