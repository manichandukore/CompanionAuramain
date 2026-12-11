from datetime import datetime, timezone, date, timedelta
from sqlalchemy.orm import Session
from app.core.security import get_password_hash
from app.models.user import User, Profile
from app.models.symptom import BodyRegion, Symptom, SymptomHistory
from app.models.check_in import CheckIn
from app.models.medication import Medication, Schedule
from app.models.emergency import EmergencyContact
from app.models.audit import AuditLog

# Stable anatomical body regions matching Senior Sathi Body Map SVG specs (26 regions)
DEFAULT_BODY_REGIONS = [
    # Anterior & Both Views
    {"region_code": "head", "name": "Head & Cranium", "anatomical_side": "midline", "view_orientation": "both", "svg_path_id": "region-head", "pin_x": 170.0, "pin_y": 46.0},
    {"region_code": "neck", "name": "Cervical Neck", "anatomical_side": "midline", "view_orientation": "both", "svg_path_id": "region-neck", "pin_x": 170.0, "pin_y": 84.0},
    {"region_code": "shoulder-r", "name": "Right Shoulder", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-shoulder-r", "pin_x": 122.0, "pin_y": 114.0},
    {"region_code": "shoulder-l", "name": "Left Shoulder", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-shoulder-l", "pin_x": 222.0, "pin_y": 114.0},
    {"region_code": "chest", "name": "Chest / Thoracic Anterior", "anatomical_side": "midline", "view_orientation": "anterior", "svg_path_id": "region-chest", "pin_x": 170.0, "pin_y": 125.0},
    {"region_code": "abdomen", "name": "Abdomen", "anatomical_side": "midline", "view_orientation": "anterior", "svg_path_id": "region-abdomen", "pin_x": 170.0, "pin_y": 170.0},
    {"region_code": "pelvis", "name": "Pelvis & Hips Anterior", "anatomical_side": "midline", "view_orientation": "anterior", "svg_path_id": "region-pelvis", "pin_x": 170.0, "pin_y": 215.0},
    {"region_code": "arm-upper-r", "name": "Right Upper Arm", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-arm-upper-r", "pin_x": 110.0, "pin_y": 140.0},
    {"region_code": "elbow-r", "name": "Right Elbow", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-elbow-r", "pin_x": 100.0, "pin_y": 175.0},
    {"region_code": "forearm-r", "name": "Right Forearm", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-forearm-r", "pin_x": 95.0, "pin_y": 210.0},
    {"region_code": "hand-r", "name": "Right Wrist & Hand", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-hand-r", "pin_x": 85.0, "pin_y": 260.0},
    {"region_code": "arm-upper-l", "name": "Left Upper Arm", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-arm-upper-l", "pin_x": 230.0, "pin_y": 140.0},
    {"region_code": "elbow-l", "name": "Left Elbow", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-elbow-l", "pin_x": 240.0, "pin_y": 175.0},
    {"region_code": "forearm-l", "name": "Left Forearm", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-forearm-l", "pin_x": 245.0, "pin_y": 210.0},
    {"region_code": "hand-l", "name": "Left Wrist & Hand", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-hand-l", "pin_x": 255.0, "pin_y": 260.0},
    {"region_code": "thigh-r", "name": "Right Thigh", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-thigh-r", "pin_x": 145.0, "pin_y": 280.0},
    {"region_code": "thigh-l", "name": "Left Thigh", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-thigh-l", "pin_x": 195.0, "pin_y": 280.0},
    {"region_code": "knee-r", "name": "Right Knee", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-knee-r", "pin_x": 143.0, "pin_y": 353.0},
    {"region_code": "knee-l", "name": "Left Knee", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-knee-l", "pin_x": 196.0, "pin_y": 353.0},
    {"region_code": "shin-r", "name": "Right Shin / Lower Leg", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-shin-r", "pin_x": 143.0, "pin_y": 418.0},
    {"region_code": "shin-l", "name": "Left Shin / Lower Leg", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-shin-l", "pin_x": 197.0, "pin_y": 418.0},
    {"region_code": "foot-r", "name": "Right Ankle & Foot", "anatomical_side": "right", "view_orientation": "both", "svg_path_id": "region-foot-r", "pin_x": 139.0, "pin_y": 480.0},
    {"region_code": "foot-l", "name": "Left Ankle & Foot", "anatomical_side": "left", "view_orientation": "both", "svg_path_id": "region-foot-l", "pin_x": 201.0, "pin_y": 480.0},
    # Posterior Specifics
    {"region_code": "thoracic", "name": "Upper Back / Thoracic Spine", "anatomical_side": "midline", "view_orientation": "posterior", "svg_path_id": "region-thoracic", "pin_x": 170.0, "pin_y": 128.0},
    {"region_code": "lumbar", "name": "Lower Back / Lumbar Spine", "anatomical_side": "midline", "view_orientation": "posterior", "svg_path_id": "region-lumbar", "pin_x": 170.0, "pin_y": 175.0},
    {"region_code": "glutes", "name": "Gluteal Region / Sacrum", "anatomical_side": "midline", "view_orientation": "posterior", "svg_path_id": "region-glutes", "pin_x": 170.0, "pin_y": 220.0},
]


def seed_development_data(db: Session) -> None:
    """Populate baseline seed data for local testing and initial development."""
    # 1. Prune legacy regions if any
    valid_codes = {r["region_code"] for r in DEFAULT_BODY_REGIONS}
    legacy = db.query(BodyRegion).filter(~BodyRegion.region_code.in_(valid_codes)).all()
    for leg in legacy:
        db.delete(leg)
    db.flush()

    # Seed or update all 26 canonical Body Regions
    for reg_data in DEFAULT_BODY_REGIONS:
        region = db.query(BodyRegion).filter(BodyRegion.region_code == reg_data["region_code"]).first()
        if not region:
            region = BodyRegion(
                id=reg_data["region_code"],
                region_code=reg_data["region_code"],
                name=reg_data["name"],
                anatomical_side=reg_data["anatomical_side"],
                view_orientation=reg_data["view_orientation"],
                svg_path_id=reg_data["svg_path_id"],
                pin_x=reg_data["pin_x"],
                pin_y=reg_data["pin_y"],
            )
            db.add(region)
        else:
            region.name = reg_data["name"]
            region.anatomical_side = reg_data["anatomical_side"]
            region.view_orientation = reg_data["view_orientation"]
            region.svg_path_id = reg_data["svg_path_id"]
            region.pin_x = reg_data["pin_x"]
            region.pin_y = reg_data["pin_y"]
    db.flush()

    # 2. Seed Default Senior Citizen (Demo User)
    demo_user = db.query(User).filter(User.email == "senior@example.com").first()
    if not demo_user:
        demo_user = User(
            id="usr_demo_user_01",
            email="senior@example.com",
            phone="+91 00000 00000",
            hashed_password=get_password_hash("Demo-Only-Change-Me!"),
            is_active=True,
            is_verified=True,
            role="patient",
        )
        db.add(demo_user)
        db.flush()

        profile = Profile(
            id="prof_demo_user_01",
            user_id=demo_user.id,
            full_name="Demo User",
            age=68,
            gender="Female",
            city="New Delhi",
            blood_group="B+",
            primary_caregiver_name="Caregiver Example",
            primary_caregiver_phone="+91 00000 00001",
            primary_caregiver_relation="Son",
            primary_doctor_name="Dr. Example",
            primary_doctor_phone="+91 00000 00003",
            primary_doctor_clinic="Example Clinic",
            font_size="normal",
            high_contrast=False,
            voice_hints=True,
            sms_notifications=True,
            whatsapp_alerts=True,
            email_summary=True,
            caregiver_sync=True,
        )
        db.add(profile)

        # Emergency Contact
        cg_contact = EmergencyContact(
            id="em_c_01",
            user_id=demo_user.id,
            name="Caregiver Example",
            relationship_name="Son & Primary Caregiver",
            phone="+91 00000 00001",
            alt_phone="+91 00000 00002",
            is_primary=True,
            address="Example Address, New Delhi",
            can_receive_sos=True,
            whatsapp_enabled=True,
        )
        db.add(cg_contact)

        # Baseline Prescription
        med = Medication(
            id="med_telmisartan_01",
            user_id=demo_user.id,
            name="Telmisartan 40mg",
            dosage="1 tablet (40mg)",
            form="tablet",
            frequency="once_daily",
            instructions="with_meal",
            purpose="Blood pressure control",
            prescribed_by="Dr. Example",
            start_date="2024-01-15",
            current_stock=24,
            refill_threshold=7,
            color_tag="#247C83",
            notes="Take consistently with afternoon lunch",
            is_active=True,
        )
        db.add(med)
        db.flush()

        sched = Schedule(
            id="sch_telm_01",
            medication_id=med.id,
            user_id=demo_user.id,
            scheduled_time="13:00",
            scheduled_slot="afternoon",
            dosage_amount="1 tablet",
            is_active=True,
        )
        db.add(sched)

        # 3. Seed Baseline Symptoms for Demo User
        knee_sym = Symptom(
            id="sym_knee_r_01",
            user_id=demo_user.id,
            region_id="knee-r",
            region_name="Right Knee",
            anatomical_side="right",
            symptom_name="Right Knee Joint Pain",
            pain_score=6,
            pain_type="dull-ache",
            onset_duration="3 days (since Oct 21)",
            frequency="on-movement",
            status="monitoring",
            aggravating_factors="Stair climbing, morning movement",
            relieving_factors="Warm compress application, rest",
            notes="Reported pain on medial compartment when ascending stairs. Relieved partially after heat therapy.",
            source="aura_chat",
            verified_by_patient=True,
            logged_at=datetime.now(timezone.utc) - timedelta(days=3),
        )
        db.add(knee_sym)
        db.flush()

        knee_hist = SymptomHistory(
            id="sym_hist_knee_01",
            symptom_id=knee_sym.id,
            user_id=demo_user.id,
            previous_status=None,
            new_status="monitoring",
            pain_score=6,
            notes="Initial clinical notation from Aura consultation.",
            changed_by="patient",
        )
        db.add(knee_hist)

        lumbar_sym = Symptom(
            id="sym_lumbar_02",
            user_id=demo_user.id,
            region_id="lumbar",
            region_name="Lower Back / Lumbar",
            anatomical_side="midline",
            symptom_name="Lower Back Morning Stiffness",
            pain_score=7,
            pain_type="stiffness",
            onset_duration="1 week",
            frequency="morning-only",
            status="attention",
            aggravating_factors="Prolonged sitting, bending forward",
            relieving_factors="Gentle lumbar stretches",
            notes="Requires assistance getting out of low chair in the morning. Flagged for Dr. Example review.",
            source="manual_entry",
            verified_by_patient=True,
            logged_at=datetime.now(timezone.utc) - timedelta(days=7),
        )
        db.add(lumbar_sym)
        db.flush()

        lumbar_hist = SymptomHistory(
            id="sym_hist_lumbar_01",
            symptom_id=lumbar_sym.id,
            user_id=demo_user.id,
            previous_status=None,
            new_status="attention",
            pain_score=7,
            notes="Initial self-reported lumbar stiffness via Body Map.",
            changed_by="patient",
        )
        db.add(lumbar_hist)

        # 4. Seed Baseline Check-Ins for Demo User
        today_str = date.today().isoformat()
        yesterday_str = (date.today() - timedelta(days=1)).isoformat()

        chk_today = CheckIn(
            id="chk_today",
            user_id=demo_user.id,
            checkin_date=today_str,
            time_of_day="morning",
            mood="good",
            sleep_hours=7.0,
            sleep_quality="sound",
            energy_level="normal",
            pain_score=3,
            pain_location="Right Knee",
            systolic_bp=128,
            diastolic_bp=82,
            blood_sugar=118,
            blood_sugar_type="fasting",
            weight_kg=64.5,
            symptom_notes="Knee feels slightly stiff on waking, better after warm bath.",
            meds_taken_confirmed=True,
            water_glasses=5,
            is_draft=False,
        )
        db.add(chk_today)

        chk_yesterday = CheckIn(
            id="chk_yesterday",
            user_id=demo_user.id,
            checkin_date=yesterday_str,
            time_of_day="morning",
            mood="neutral",
            sleep_hours=6.5,
            sleep_quality="interrupted",
            energy_level="normal",
            pain_score=4,
            pain_location="Right Knee",
            systolic_bp=130,
            diastolic_bp=84,
            blood_sugar=122,
            blood_sugar_type="fasting",
            weight_kg=64.6,
            symptom_notes="Woke up at 3 AM once, otherwise calm morning.",
            meds_taken_confirmed=True,
            water_glasses=6,
            is_draft=False,
        )
        db.add(chk_yesterday)

        # Audit log for seed initialization
        audit_entry = AuditLog(
            action="SEED_DATA_INITIALIZED",
            entity_type="SYSTEM",
            entity_id="ROOT",
            user_id=demo_user.id,
            details={"description": "Baseline development seed initialized with 26 body regions, check-ins, and symptoms."},
        )
        db.add(audit_entry)
    else:
        # User already exists - ensure credentials remain reset to default development password
        demo_user.hashed_password = get_password_hash("Demo-Only-Change-Me!")
        demo_user.is_active = True

    db.commit()
