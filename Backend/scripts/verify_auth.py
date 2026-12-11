"""
Live verification script for Senior Sathi Auth & Profile APIs.
Exercises all 10 Batch 2 endpoints and prints actual payloads and status codes.
"""
import sys
import os
import json

# Ensure backend root is on Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter
from app.core.database import SessionLocal
from app.core.seed import seed_development_data

def run_verification():
    print("=" * 70)
    print("SENIOR SATHI BACKEND - BATCH 2 LIVE VERIFICATION")
    print("=" * 70)

    # Reset rate limiter and seed DB
    auth_rate_limiter.clear()
    db = SessionLocal()
    seed_development_data(db)
    db.close()

    client = TestClient(app)
    results = []

    # 1. POST /api/v1/auth/register
    print("\n1. Testing POST /api/v1/auth/register")
    import time
    timestamp = int(time.time())
    reg_payload = {
        "name": f"Kavitha Raman",
        "email": f"kavitha.{timestamp}@example.com",
        "phone": f"+91 94440 {timestamp % 100000:05d}",
        "age": 69,
        "gender": "Female",
        "city": "Chennai",
        "bloodGroup": "B+",
        "emergencyContact": "+91 94440 98765",
        "preferredLanguage": "Tamil",
        "password": "SecurePassword123#",
        "caregiverName": "Arjun Raman",
        "caregiverPhone": "+91 94440 88888"
    }
    r = client.post("/api/v1/auth/register", json=reg_payload)
    print(f"Status: {r.status_code}")
    print(f"Cookies: {dict(r.cookies)}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 201, f"Expected 201, got {r.status_code}"
    kavitha_token = r.json()["accessToken"]
    kavitha_cookie = r.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    results.append(("POST /api/v1/auth/register", r.status_code, "Created"))

    # 2. POST /api/v1/auth/login (with email)
    print("\n2. Testing POST /api/v1/auth/login (Seed User)")
    login_payload = {
        "identifier": "senior@example.com",
        "password": "Demo-Only-Change-Me!"
    }
    r = client.post("/api/v1/auth/login", json=login_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200, f"Expected 200, got {r.status_code}"
    demo_user_token = r.json()["accessToken"]
    demo_user_refresh_cookie = r.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    results.append(("POST /api/v1/auth/login", r.status_code, "OK"))

    # 3. GET /api/v1/users/me
    print("\n3. Testing GET /api/v1/users/me (Demo User)")
    r = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {demo_user_token}"})
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("GET /api/v1/users/me", r.status_code, "OK"))

    # 4. PATCH /api/v1/users/me
    print("\n4. Testing PATCH /api/v1/users/me")
    patch_payload = {
        "city": "Bengaluru South",
        "medicalConditions": ["Hypertension", "Mild Arthritis"],
        "allergies": ["Sulfa drugs", "Penicillin"]
    }
    r = client.patch("/api/v1/users/me", headers={"Authorization": f"Bearer {demo_user_token}"}, json=patch_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("PATCH /api/v1/users/me", r.status_code, "OK"))

    # 5. GET /api/v1/users/me/preferences
    print("\n5. Testing GET /api/v1/users/me/preferences")
    r = client.get("/api/v1/users/me/preferences", headers={"Authorization": f"Bearer {demo_user_token}"})
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("GET /api/v1/users/me/preferences", r.status_code, "OK"))

    # 6. PATCH /api/v1/users/me/preferences
    print("\n6. Testing PATCH /api/v1/users/me/preferences")
    pref_payload = {
        "fontSize": "large",
        "voiceInput": True,
        "highContrast": True,
        "dailySummaryTime": "08:30"
    }
    r = client.patch("/api/v1/users/me/preferences", headers={"Authorization": f"Bearer {demo_user_token}"}, json=pref_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("PATCH /api/v1/users/me/preferences", r.status_code, "OK"))

    # 7. POST /api/v1/auth/refresh
    print("\n7. Testing POST /api/v1/auth/refresh (via Cookie)")
    client.cookies.set(settings.REFRESH_TOKEN_COOKIE_NAME, demo_user_refresh_cookie)
    r = client.post("/api/v1/auth/refresh")
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    new_demo_user_token = r.json()["accessToken"]
    new_refresh_cookie = r.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    results.append(("POST /api/v1/auth/refresh", r.status_code, "OK"))

    # 8. POST /api/v1/auth/forgot-password (Development-only debugResetToken)
    print("\n8. Testing POST /api/v1/auth/forgot-password")
    r = client.post("/api/v1/auth/forgot-password", json={"identifier": "senior@example.com"})
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    reset_token = r.json().get("debugResetToken")
    assert reset_token is not None
    results.append(("POST /api/v1/auth/forgot-password", r.status_code, "OK"))

    # 9. POST /api/v1/auth/reset-password
    print("\n9. Testing POST /api/v1/auth/reset-password")
    reset_payload = {
        "token": reset_token,
        "newPassword": "NewSuperPassword2026#"
    }
    r = client.post("/api/v1/auth/reset-password", json=reset_payload)
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("POST /api/v1/auth/reset-password", r.status_code, "OK"))

    # 10. POST /api/v1/auth/logout
    print("\n10. Testing POST /api/v1/auth/logout")
    # Login again with new password
    login_again = client.post("/api/v1/auth/login", json={"identifier": "senior@example.com", "password": "NewSuperPassword2026#"})
    active_token = login_again.json()["accessToken"]
    active_refresh = login_again.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    client.cookies.set(settings.REFRESH_TOKEN_COOKIE_NAME, active_refresh)
    r = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {active_token}"})
    print(f"Status: {r.status_code}")
    print(f"Response: {json.dumps(r.json(), indent=2)}")
    assert r.status_code == 200
    results.append(("POST /api/v1/auth/logout", r.status_code, "OK"))

    print("\n" + "=" * 70)
    print("VERIFICATION SUMMARY:")
    for ep, status_code, label in results:
        print(f"  {ep:<38} -> HTTP {status_code} ({label})")
    print("=" * 70)
    print("ALL 10 ENDPOINTS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    run_verification()
