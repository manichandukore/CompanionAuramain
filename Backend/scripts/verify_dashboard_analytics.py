"""
Live verification script for Senior Sathi Batch 8:
Aggregated Dashboard Summary & Health Analytics APIs.
"""
from datetime import date, datetime, timedelta, timezone
import json
import os
import sys

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from fastapi.testclient import TestClient
from app.main import app

def run_verification():
    client = TestClient(app)
    print("=" * 80)
    print("SENIOR SATHI - BATCH 8: DASHBOARD & HEALTH ANALYTICS VERIFICATION")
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

    # 2. Test Dashboard Summary
    print("\n[Step 2] Testing Dashboard Summary API (GET /api/v1/dashboard/summary)...")
    dash_res = client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash_res.status_code == 200, f"Dashboard summary failed: {dash_res.text}"
    dash = dash_res.json()
    print(f"✓ Today Date: {dash['todayDate']}")
    print(f"✓ Today Check-In Completed: {dash['todayCheckIn']['completed']}")
    if dash['todayCheckIn']['completed']:
        print(f"    - Mood: {dash['todayCheckIn']['mood']}, Sleep: {dash['todayCheckIn']['sleepHours']}h, Pain: {dash['todayCheckIn']['painScore']}/10")
    print(f"✓ Today Doses: {dash['todayDoses']['taken']} taken of {dash['todayDoses']['total']} scheduled ({dash['todayDoses']['completionPercentage']}%)")
    print(f"✓ Active Symptoms Count: {dash['activeSymptomsCount']}")
    print(f"✓ Upcoming Appointments Count: {len(dash['upcomingAppointments'])}")
    if dash['nearestAppointment']:
        print(f"    - Nearest: Dr. {dash['nearestAppointment']['doctorName']} ({dash['nearestAppointment']['clinicHospital']})")
    print(f"✓ 7-Day Adherence Rate: {dash['adherenceRate7d']}% | Check-in Consistency: {dash['checkinCompletionRate7d']}%")
    print(f"✓ Weekly Trend Data Points: {len(dash['weeklyTrend'])} (AreaChart ready)")
    if dash['recentVitals']:
        print(f"✓ Recent Vitals: BP {dash['recentVitals']['systolicBp']}/{dash['recentVitals']['diastolicBp']} mmHg (Date: {dash['recentVitals']['recordedDate']})")
    print(f"✓ Active SOS Emergency Flag: {dash['activeSosAlert']}")

    # 3. Test Analytics Overview (7d, 30d, 90d)
    print("\n[Step 3] Testing Analytics Overview across 7d, 30d, 90d windows (GET /api/v1/analytics/overview)...")
    for period in ["7d", "30d", "90d"]:
        ov_res = client.get(f"/api/v1/analytics/overview?period={period}", headers=headers)
        assert ov_res.status_code == 200, f"Overview {period} failed: {ov_res.text}"
        ov = ov_res.json()
        print(f"✓ Period: {ov['period']} ({ov['dateRange']['startDate']} to {ov['dateRange']['endDate']})")
        print(f"    - Overall Adherence: {ov['overallAdherencePercentage']}% ({ov['totalDosesTaken']}/{ov['totalDosesScheduled']} doses)")
        print(f"    - Check-in Completion: {ov['checkinCompletionRate']}% ({ov['totalCheckinsLogged']}/{ov['expectedCheckins']} days)")
        print(f"    - Avg Sleep: {ov['averageSleepHours']} hrs | Mean Pain: {ov['meanPainScore']}/10")
        print(f"    - Trend Series: {len(ov['adherenceTrend'])} adherence points, {len(ov['sleepAndPainTrend'])} sleep/pain points")
        mood_strs = [f"{m['name']}: {m['value']}d" for m in ov['moodDistribution']]
        print(f"    - Mood Breakdown: {', '.join(mood_strs)}")
        print(f"    - Clinical Observations ({len(ov['clinicalObservations'])}):")
        for o in ov['clinicalObservations']:
            print(f"        * {o}")

    # 4. Test Symptom Analytics
    print("\n[Step 4] Testing Symptom Progression & Distributions (GET /api/v1/analytics/symptoms)...")
    sym_res = client.get("/api/v1/analytics/symptoms?period=7d", headers=headers)
    assert sym_res.status_code == 200, f"Symptom analytics failed: {sym_res.text}"
    sym_data = sym_res.json()
    print(f"✓ Total Symptoms Logged: {sym_data['totalSymptomsLogged']} (Active: {sym_data['activeSymptomsCount']}, Resolved: {sym_data['resolvedSymptomsCount']})")
    print(f"✓ Overall Mean Pain Severity: {sym_data['averagePainScore']}/10")
    print(f"✓ Pain Progression Series: {len(sym_data['painProgression'])} daily points")
    print(f"✓ Frequency Items ({len(sym_data['symptomFrequency'])}):")
    for f in sym_data['symptomFrequency']:
        print(f"    - {f['symptom']}: {f['count']} logs ({f['percentage']}%) - Mean Pain: {f['averagePain']}/10")
    pt_strs = [f"{p['painType']}: {p['count']}" for p in sym_data['painTypeDistribution']]
    print(f"✓ Pain Types: {', '.join(pt_strs)}")
    sd_strs = [f"{s['side']}: {s['count']}" for s in sym_data['anatomicalSideDistribution']]
    print(f"✓ Anatomical Sides: {', '.join(sd_strs)}")

    # 5. Test Medication Analytics
    print("\n[Step 5] Testing Medication Analytics & Adherence (GET /api/v1/analytics/medications)...")
    med_res = client.get("/api/v1/analytics/medications?period=7d", headers=headers)
    assert med_res.status_code == 200, f"Medication analytics failed: {med_res.text}"
    med_data = med_res.json()
    print(f"✓ Overall Adherence: {med_data['overallAdherencePercentage']}% ({med_data['totalTaken']}/{med_data['totalScheduled']} taken)")
    print(f"✓ Missed: {med_data['totalMissed']} | Skipped: {med_data['totalSkipped']}")
    print(f"✓ Daily Trend Points: {len(med_data['dailyTrend'])}")
    print(f"✓ Per-Medication Breakdown ({len(med_data['perMedication'])}):")
    for m in med_data['perMedication']:
        print(f"    - {m['name']} ({m['dosage']}): {m['adherencePercentage']}% adherence | Stock: {m['currentStock']} (Low Stock Alert: {m['isLowStock']})")
    print(f"✓ Diurnal Slot Adherence:")
    for sl in med_data['slotBreakdown']:
        print(f"    - {sl['slot'].capitalize()}: {sl['adherencePercentage']}% ({sl['taken']}/{sl['scheduled']})")
    print(f"✓ Refill Threshold Alerts Count: {len(med_data['refillAlerts'])}")

    # 6. Test Export APIs (JSON & CSV)
    print("\n[Step 6] Testing Clinical Export APIs (JSON & CSV)...")
    exp_json = client.get("/api/v1/analytics/export?period=7d&format=json", headers=headers)
    assert exp_json.status_code == 200, f"JSON export failed: {exp_json.text}"
    jdata = exp_json.json()
    print(f"✓ JSON Export Title: {jdata['reportTitle']}")
    print(f"    - Patient: {jdata['patient']['fullName']}, Age: {jdata['patient']['age']}, City: {jdata['patient']['city']}")
    print(f"    - Daily Logs: {len(jdata['dailyLogs'])} days compiled")
    print(f"    - Active Meds: {len(jdata['activeMedications'])}, Active Symptoms: {len(jdata['activeSymptoms'])}")
    print(f"    - Disclaimer: {jdata['disclaimer'][:80]}...")

    exp_csv = client.get("/api/v1/analytics/export?period=7d&format=csv", headers=headers)
    assert exp_csv.status_code == 200, f"CSV export failed: {exp_csv.text}"
    assert "text/csv" in exp_csv.headers["content-type"]
    print(f"✓ CSV Export Content-Type: {exp_csv.headers['content-type']}")
    print(f"✓ CSV First 3 Lines:\n" + "\n".join(exp_csv.text.splitlines()[:3]))

    # 7. Test Empty Dataset Safety
    print("\n[Step 7] Testing empty dataset resilience for brand-new elder user...")
    reg_res = client.post("/api/v1/auth/register", json={
        "name": "Devi Prasad",
        "email": f"devi.prasad.{int(datetime.now().timestamp())}@example.com",
        "phone": f"+91 98888 {int(datetime.now().timestamp()) % 100000:05d}",
        "age": 75,
        "gender": "Male",
        "city": "Chennai",
        "password": "SecurePassword123#",
    })
    assert reg_res.status_code == 201
    new_token = reg_res.json()["accessToken"]
    new_headers = {"Authorization": f"Bearer {new_token}"}

    empty_dash = client.get("/api/v1/dashboard/summary", headers=new_headers)
    assert empty_dash.status_code == 200
    assert empty_dash.json()["todayCheckIn"]["completed"] is False
    assert empty_dash.json()["todayDoses"]["total"] == 0

    empty_ov = client.get("/api/v1/analytics/overview?period=7d", headers=new_headers)
    assert empty_ov.status_code == 200
    assert empty_ov.json()["checkinCompletionRate"] == 0.0
    print("✓ Empty user safety confirmed: ZeroDivisionError and 500 errors successfully prevented.")

    print("\n" + "=" * 80)
    print("ALL 7 DASHBOARD & ANALYTICS VERIFICATION STEPS PASSED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_verification()
