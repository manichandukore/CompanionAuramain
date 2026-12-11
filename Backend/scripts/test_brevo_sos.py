"""
Senior Sathi - Brevo SOS Email Integration Test Script.
Validates email template generation, recipient filtering, and configuration handling.
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timezone

# Ensure Backend root is in sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.core.config import settings
from app.services.brevo_service import brevo_service

def test_brevo_integration():
    print("==================================================")
    print("Senior Sathi - Brevo SOS Email Service Test")
    print("==================================================")
    print(f"Brevo Enabled:     {settings.BREVO_ENABLED}")
    print(f"Sender Name:       {settings.BREVO_SENDER_NAME}")
    print(f"Sender Email:      {settings.BREVO_SENDER_EMAIL}")
    print(f"API Key Present:   {'YES' if bool(settings.BREVO_API_KEY) else 'NO (Simulation Mode)'}")
    print(f"Is Configured:     {brevo_service.is_configured}")
    print("--------------------------------------------------")

    # Sample Elder & Caregiver Data
    elder_name = "Demo User"
    elder_phone = "+91 00000 00000"
    elder_address = "Example Address, New Delhi"
    caregiver_name = "Caregiver Example"
    caregiver_email = "rahul.sharma@example.com"
    notes = "Elder pressed red emergency SOS button on dashboard."

    print("Generating sample SOS HTML alert...")
    html = brevo_service._build_sos_html(
        elder_name=elder_name,
        elder_phone=elder_phone,
        elder_address=elder_address,
        contact_name=caregiver_name,
        notes=notes,
        alert_time_str=datetime.now(timezone.utc).strftime("%A, %d %b %Y, %I:%M %p"),
    )

    assert "CRITICAL HEALTH ALERT" in html
    assert elder_name in html
    assert elder_phone in html
    assert caregiver_name in html
    assert "112" in html
    print("[PASS] HTML alert template validated successfully! (Length:", len(html), "bytes)")

    print("\nDispatching test alert through brevo_service.send_sos_alert...")
    result = brevo_service.send_sos_alert(
        elder_name=elder_name,
        elder_phone=elder_phone,
        elder_address=elder_address,
        contact_name=caregiver_name,
        contact_email=caregiver_email,
        notes=notes,
    )
    print(f"[RESULT]: {result}")

    print("\nTesting batch dispatch...")
    batch_result = brevo_service.send_sos_alerts_batch(
        elder_name=elder_name,
        elder_phone=elder_phone,
        elder_address=elder_address,
        contacts=[
            {"name": "Caregiver Example", "email": "rahul.sharma@example.com"},
            {"name": "Pooja Verma", "email": "pooja.verma@example.com"},
            {"name": "Contact Without Email", "email": ""},
        ],
        notes=notes,
    )
    print(f"[BATCH RESULT]: {batch_result}")
    assert len(batch_result) == 2  # Skipped contact with empty email
    print("[PASS] Batch recipient filtering validated successfully!")

    print("==================================================")
    print("ALL BREVO SOS EMAIL TESTS PASSED!")
    print("==================================================")

if __name__ == "__main__":
    test_brevo_integration()

