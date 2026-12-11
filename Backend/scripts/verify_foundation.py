import os
import sys
import time
import threading

# Add Backend root directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uvicorn
import httpx
from app.main import app

def run_server():
    uvicorn.run(app, host="127.0.0.1", port=8002, log_level="warning")

def verify():
    time.sleep(1.5)
    base_url = "http://127.0.0.1:8002"
    
    print("\n--- 1. Testing GET / (Root Endpoint) ---")
    r_root = httpx.get(f"{base_url}/")
    print("Status:", r_root.status_code)
    print("Response Body:", r_root.json())
    
    print("\n--- 2. Testing GET /health (Quick Liveness Probe) ---")
    r_health = httpx.get(f"{base_url}/health")
    print("Status:", r_health.status_code)
    print("Response Body:", r_health.json())
    
    print("\n--- 3. Testing GET /api/v1/health (Deep Database Health Check) ---")
    r_api_health = httpx.get(f"{base_url}/api/v1/health")
    print("Status:", r_api_health.status_code)
    print("Response Body:", r_api_health.json())
    
    print("\n--- 4. Testing CORS Headers ---")
    r_cors = httpx.options(
        f"{base_url}/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        }
    )
    print("OPTIONS /health ->", r_cors.status_code)
    print("Access-Control-Allow-Origin:", r_cors.headers.get("access-control-allow-origin"))
    print("Access-Control-Allow-Methods:", r_cors.headers.get("access-control-allow-methods"))
    print("Access-Control-Allow-Credentials:", r_cors.headers.get("access-control-allow-credentials"))

if __name__ == "__main__":
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    verify()
    print("\nLive foundation verification completed successfully!")
