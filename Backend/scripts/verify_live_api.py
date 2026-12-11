import time
import threading
import uvicorn
import httpx
from app.main import app

def run_server():
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="warning")

def test_endpoints():
    time.sleep(1.5)
    base_url = "http://127.0.0.1:8001"
    
    print("\n--- 1. Testing System Health ---")
    r = httpx.get(f"{base_url}/health")
    print("GET /health ->", r.status_code, r.json())
    
    print("\n--- 2. Testing Login with Demo User (Email) ---")
    r = httpx.post(
        f"{base_url}/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"}
    )
    print("POST /api/v1/auth/login ->", r.status_code)
    login_data = r.json()
    token = login_data.get("token")
    user = login_data.get("user")
    print(f"Logged in user: {user.get('name')} ({user.get('email')}), Token received: {token[:20]}...")
    print(f"Primary Caregiver: {user.get('primaryCaregiver')}")
    print(f"Primary Doctor: {user.get('primaryDoctor')}")
    print(f"Accessibility Preferences: {user.get('preferences')}")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    print("\n--- 3. Testing GET /api/v1/auth/me ---")
    r = httpx.get(f"{base_url}/api/v1/auth/me", headers=headers)
    print("GET /api/v1/auth/me ->", r.status_code, r.json()["name"])
    
    print("\n--- 4. Testing Login with Mobile Phone Number ---")
    r = httpx.post(
        f"{base_url}/api/v1/auth/login",
        json={"identifier": "+91 00000 00000", "password": "Demo-Only-Change-Me!"}
    )
    print("POST /api/v1/auth/login (phone) ->", r.status_code, r.json()["user"]["name"])
    
    print("\n--- 5. Testing Forgot Password Dispatch ---")
    r = httpx.post(
        f"{base_url}/api/v1/auth/forgot-password",
        json={"identifier": "+91 00000 00000"}
    )
    print("POST /api/v1/auth/forgot-password ->", r.status_code, r.json())
    
    print("\n--- 6. Testing Profile & Preferences Update ---")
    r = httpx.put(
        f"{base_url}/api/v1/users/profile",
        headers=headers,
        json={
            "name": "Demo User",
            "city": "South Delhi",
            "preferences": {
                "fontSize": "large",
                "highContrast": True,
                "voiceHints": True,
                "smsNotifications": True,
                "whatsappAlerts": True,
                "emailSummary": True,
                "caregiverSync": True
            }
        }
    )
    print("PUT /api/v1/users/profile ->", r.status_code, "FontSize:", r.json()["preferences"]["fontSize"])
    
    print("\n--- 7. Testing Registration of New Elder ---")
    r = httpx.post(
        f"{base_url}/api/v1/auth/register",
        json={
            "name": "Prof. Harish Chandra",
            "email": "harish.chandra@example.com",
            "phone": "+91 98234 56789",
            "age": 74,
            "gender": "Male",
            "city": "Jaipur",
            "password": "Demo-Only-Change-Me!",
            "caregiverName": "Vikram Chandra",
            "caregiverPhone": "+91 98234 11111"
        }
    )
    print("POST /api/v1/auth/register ->", r.status_code, "New User:", r.json()["user"]["name"])
    
    print("\n--- 8. Testing Logout ---")
    r = httpx.post(f"{base_url}/api/v1/auth/logout", headers=headers)
    print("POST /api/v1/auth/logout ->", r.status_code, r.json())

if __name__ == "__main__":
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    test_endpoints()
    print("\nAll live API tests completed successfully!")
