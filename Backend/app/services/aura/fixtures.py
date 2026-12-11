from datetime import datetime, date, timedelta, timezone
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.symptom import BodyRegion
from app.repositories.symptom_repository import body_region_repository, symptom_repository
from app.repositories.medication_repository import medication_repository, dose_repository
from app.repositories.appointment_repository import appointment_repository
from app.repositories.check_in_repository import check_in_repository
from app.repositories.report_repository import report_repository, report_observation_repository
from app.services.aura.symptom_keywords import (
    has_health_symptom_keyword,
    is_systemic_health_report,
)

# Mapping natural language body terms to canonical 26 region codes
BODY_TERM_MAPPINGS: List[Tuple[str, str, str]] = [
    # (regex_pattern, region_code, display_name)
    (r"\bhead(ache)?\b|\bmigraine\b|\bforehead\b|\btemple\b|\btalanoppi\b|\btalnoppi\b|తలనొప్పి|తల|తలా|తలకాయ", "head", "Head & Cranium"),
    (r"\bneck\b|\bcervical\b|\bstiff\s+neck\b|మెడ", "neck", "Cervical Neck"),
    (r"\bright\s+shoulder\b", "shoulder-r", "Right Shoulder"),
    (r"\bleft\s+shoulder\b", "shoulder-l", "Left Shoulder"),
    (r"\bshoulder\b|భుజం", "shoulder-r", "Right Shoulder"),
    (r"\bchest\b|\bribs?\b|ఛాతీ|గుండె", "chest", "Chest / Thoracic Anterior"),
    (r"\bupper\s+back\b|\bthoracic\b|\bspine\b", "thoracic", "Upper Back / Thoracic Spine"),
    (r"\blower\s+back\b|\blumbar\b|\bbackache\b|\bback\s+pain\b|\bveepu\b|నడుము|వీపు", "lumbar", "Lower Back / Lumbar Spine"),
    (r"\bstomach\b|\btummy\b|\bbelly\b|\babdomen\b|\babdominal\b|\bkadupu\b|కడుపు", "abdomen", "Abdomen"),
    (r"\bhip\b|\bpelvis\b|\bgroin\b", "pelvis", "Pelvis & Hips Anterior"),
    (r"\bright\s+knee\b", "knee-r", "Right Knee"),
    (r"\bleft\s+knee\b", "knee-l", "Left Knee"),
    (r"\bknee\b|\bknees\b|\bmokalu\b|\bmokali\b|మోకాలి|మోకాలు|మోకాళ్ళు", "knee-r", "Right Knee"),
    (r"\bright\s+ankle\b|\bright\s+foot\b", "foot-r", "Right Ankle & Foot"),
    (r"\bleft\s+ankle\b|\bleft\s+foot\b", "foot-l", "Left Ankle & Foot"),
    (r"\bankle\b|\bfoot\b|\bfeet\b", "foot-r", "Right Ankle & Foot"),
    (r"\bright\s+wrist\b|\bright\s+hand\b", "hand-r", "Right Wrist & Hand"),
    (r"\bleft\s+wrist\b|\bleft\s+hand\b", "hand-l", "Left Wrist & Hand"),
    (r"\bwrist\b|\bhand\b|\bfingers?\b|చేయి|చేతులు", "hand-r", "Right Wrist & Hand"),
    (r"\bright\s+elbow\b", "elbow-r", "Right Elbow"),
    (r"\bleft\s+elbow\b", "elbow-l", "Left Elbow"),
    (r"\belbow\b", "elbow-r", "Right Elbow"),
    (r"\bright\s+arm\b|\bright\s+upper\s+arm\b", "arm-upper-r", "Right Upper Arm"),
    (r"\bleft\s+arm\b|\bleft\s+upper\s+arm\b", "arm-upper-l", "Left Upper Arm"),
    (r"\bright\s+forearm\b", "forearm-r", "Right Forearm"),
    (r"\bleft\s+forearm\b", "forearm-l", "Left Forearm"),
    (r"\bright\s+thigh\b|\bright\s+leg\b", "thigh-r", "Right Thigh"),
    (r"\bleft\s+thigh\b|\bleft\s+leg\b|కాలు|కాళ్ళు", "thigh-l", "Left Thigh"),
    (r"\bright\s+shin\b", "shin-r", "Right Shin / Lower Leg"),
    (r"\bleft\s+shin\b", "shin-l", "Left Shin / Lower Leg"),
    (r"\bglutes\b|\bbuttocks\b|\bsacrum\b", "glutes", "Gluteal Region / Sacrum"),
]


def extract_body_region(text: str) -> Tuple[str, str]:
    """Extracts canonical region_code and friendly name from text."""
    normalized = text.lower()
    for pattern, code, name in BODY_TERM_MAPPINGS:
        if re.search(pattern, normalized):
            return code, name
    return "general", "General / Whole Body"


def extract_pain_score(text: str) -> int:
    """Extracts pain severity score (0 to 10), defaulting to 5."""
    lower = text.lower()
    if any(k in lower for k in ["severe", "very severe", "చాలా", "తీవ్రమైన", "భరించలేనంత", "ఎక్కువ"]):
        return 8
    if any(k in lower for k in ["mild", "slight", "కొద్దిగా", "స్వల్పంగా", "తక్కువ"]):
        return 3

    match = re.search(r"(?:pain(?:\s+is|\s+score|\s+level)?|severity|scale\s+of)\s*(\d{1,2})", text, re.IGNORECASE)
    if match:
        score = int(match.group(1))
        return min(max(score, 0), 10)
    match = re.search(r"\b([0-9]|10)\s*(?:/|out of)\s*10\b", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 5


def extract_pain_type(text: str) -> str:
    """Classifies pain character: throbbing, sharp, dull-ache, burning, stiffness, tingling."""
    lower = text.lower()
    if "sharp" in lower or "పోటు" in lower:
        return "sharp"
    if "throb" in lower or "నప్పికా" in lower or "నొప్పికా" in lower:
        return "throbbing"
    if "burn" in lower or "మంట" in lower:
        return "burning"
    if "stiff" in lower or "పట్టేసింది" in lower:
        return "stiffness"
    if "tingl" in lower or "numb" in lower or "తిమ్మిరి" in lower:
        return "tingling"
    return "dull-ache"


def classify_fixture_intent(text: str) -> str:
    """Categorizes the elder's query into one of our supported clinical intents."""
    lower = text.lower()

    # Check for explicit conversation ending intent first (with negative guard against medicines/reminders/pain)
    has_med_or_reminder = any(
        k in lower
        for k in [
            "medicine",
            "medicines",
            "medication",
            "pill",
            "pills",
            "dose",
            "tablet",
            "reminder",
            "pain",
            "dolo",
            "metformin",
            "mandulu",
            "noppi",
        ]
    )
    if not has_med_or_reminder:
        if any(
            k in lower
            for k in [
                "end conversation",
                "stop conversation",
                "close conversation",
                "end our conversation",
                "close our conversation",
                "stop talking",
                "that's all for now",
                "thats all for now",
                "that is all for now",
                "goodbye aura",
                "good bye aura",
                "bye aura",
                "see you later aura",
                "సంభాషణ ముగించు",
                "ఇక చాలు ఆరా",
                "ఆపు ఆరా",
                "ఇప్పటికి చాలు",
                "మాట్లాడటం ఆపేయి",
                "చాలు ఆరా",
                "ఇక చాలు",
                "ఇప్పటికి చాలు ఆరా",
                "inka chalu",
                "ika chalu",
                "apu aura",
                "sambhashana muginchu",
                "matladatam apeyi",
            ]
        ):
            return "end_conversation"

    # Acknowledgement intent
    if any(
        k in lower
        for k in [
            "సర్టలే",
            "సరేలే",
            "సరే",
            "అలాగే",
            "ధన్యవాదాలు",
            "థాంక్స్",
            "okay",
            "ok aura",
            "sure aura",
            "alright aura",
            "thank you aura",
            "thanks aura",
        ]
    ):
        return "acknowledgement"

    # Symptom intent: pain, ache, hurt, sore, stiffness, swelling, discomfort, fever, headache
    if any(
        k in lower
        for k in [
            "pain",
            "ache",
            "hurts",
            "hurting",
            "sore",
            "stiff",
            "swelling",
            "discomfort",
            "cramp",
            "fever",
            "headache",
            "cold",
            "cough",
            "fatigue",
            "weakness",
            "tired",
            "nausea",
            "vomiting",
            "dizziness",
            "sneezing",
            "sore throat",
            "diarrhea",
            "నీరసం",
            "అలసట",
            "వికారం",
            "వాంతులు",
            "తుమ్ములు",
            "తల తిరగడం",
            "విరేచనాలు",
            "nirasam",
            "neerasam",
            "alasata",
            "daggu",
            "jalubu",
            "jalsubu",
            "jslubu",
            "vikaram",
            "vaantulu",
            "vantulu",
            "thummulu",
            "tummulu",
            "నొప్పి",
            "నప్పికా",
            "నొప్పిగా",
            "నొప్పికా",
            "నొప్పులు",
            "నొప్పు",
            "బాధ",
            "పోటు",
            "వాపు",
            "జ్వరం",
            "దగ్గు",
            "జలుబు",
            "తలనొప్పి",
            "తల",
            "తలా",
            "నడుము",
            "వీపు",
            "మోకాలు",
            "మోకాళ్ళు",
            "కడుపు",
            "ఛాతీ",
            "గుండె",
            "తలకాయ",
            "noppi",
            "talanoppi",
            "talnoppi",
            "nappika",
            "badha",
            "potu",
            "jwaram",
        ]
    ):
        return "symptom"

    # Report intent
    if any(k in lower for k in ["blood test", "lab test", "lab report", "test report", "my report", "test results", "explain my report", "explain my blood", "latest report"]):
        return "report"

    # Appointment intent
    if any(
        k in lower
        for k in [
            "appointment",
            "doctor",
            "dr.",
            "clinic",
            "hospital visit",
            "consultation",
            "hospital",
            "డాక్టర్",
            "డాక్టరు",
            "అపాయింట్",
            "అపాయింట్‌మెంట్",
            "అప్పరిన్మెంట్",
            "అప్పాయింట్మెంట్",
            "అపాయింట్మెంట్",
            "ఎప్పరుందే",
            "ఎప్పుడుంది",
            "ఎప్పుడు",
        ]
    ):
        return "appointment"

    # Medication intent
    if any(
        k in lower
        for k in [
            "medicine",
            "medicines",
            "medication",
            "pill",
            "pills",
            "dose",
            "tablet",
            "tablets",
            "prescription",
            "metformin",
            "amlodipine",
            "atorvastatin",
            "dolo",
            "took",
            "taken",
            "missed",
            "మందు",
            "మందులు",
            "మాత్ర",
            "మాత్రలు",
            "మేడిసిన్",
            "మేడిసిను",
            "మేర్సిన్",
            "మెడిసిన్",
            "మెడిసిన్స్",
            "టాబ్లెట్",
            "డోలో",
            "వేసుకోవాలి",
            "వేస్కాలి",
            "వేసుకోవాలా",
            "వేస్కోవాలి",
            "mandulu",
            "vesukovali",
            "veskovali",
        ]
    ):
        return "medication"

    # Check-in intent
    if any(k in lower for k in ["check-in", "check in", "checkin", "vitals", "blood pressure", "slept", "sleep hours"]):
        return "checkin"

    # Health summary intent
    if any(k in lower for k in ["summary", "overview", "health status", "how am i doing", "health record"]):
        return "health_summary"

    return "general"


def _general_conversation_reply(
    text: str,
    use_telugu: bool,
    previous_response: Optional[str] = None,
) -> str:
    lower = text.casefold()
    previous = (previous_response or "").casefold()

    if any(
        phrase in lower
        for phrase in (
            "how are you",
            "how are you today",
            "how are you doing",
            "ఎలా ఉన్నావు",
            "ఎలా ఉన్నారు",
        )
    ):
        return (
            "నేను మీ మాట వినడానికి సిద్ధంగా ఉన్నాను, అడిగినందుకు ధన్యవాదాలు. మీరు ఈరోజు ఎలా ఉన్నారు?"
            if use_telugu
            else "I'm here and ready to listen, thanks for asking. How are you feeling today?"
        )

    if any(word in lower for word in ("lonely", "alone", "isolated", "ఒంటరిగా", "ఒంటరి")):
        return (
            "మీకు ఒంటరిగా అనిపిస్తోందని విని బాధగా ఉంది. నేను మీ మాట వింటాను. మీ మనసులో ఏముందో చెప్పాలనుకుంటారా?"
            if use_telugu
            else "I'm sorry you're feeling lonely. I'm here to listen. Would you like to tell me what's been on your mind?"
        )

    if any(phrase in lower for phrase in ("i am fine", "i'm fine", "i am doing well", "i feel good", "బాగున్నాను")):
        return (
            "మీరు బాగున్నారని వినడం సంతోషంగా ఉంది. ఈరోజు ఇంకేదైనా మాట్లాడాలనుకుంటున్నారా?"
            if use_telugu
            else "I'm glad to hear that. Is there anything you'd like to talk about today?"
        )

    is_greeting = any(
        phrase in lower
        for phrase in (
            "hello",
            "hi aura",
            "hey aura",
            "namaste",
            "నమస్తే",
            "నమస్కారం",
            "good morning",
            "good evening",
        )
    )
    if is_greeting:
        if any(
            phrase in previous
            for phrase in (
                "how are you feeling today",
                "how are you doing today",
                "మీరు ఈరోజు ఎలా ఉన్నారు",
            )
        ):
            return (
                "నమస్తే, మళ్లీ మాట్లాడటం బాగుంది. ఈరోజు మీ మనసులో ఏముంది?"
                if use_telugu
                else "Hello again! What's on your mind today?"
            )
        return (
            "నమస్తే! మిమ్మల్ని మళ్లీ పలకరించడం బాగుంది. మీరు ఈరోజు ఎలా ఉన్నారు?"
            if use_telugu
            else "Hello! Good to hear from you. How are you doing today?"
        )

    if use_telugu:
        return (
            "మీరు చెప్పింది సరిగ్గా అర్థం చేసుకోవాలనుకుంటున్నాను. దాని గురించి కొంచెం వివరంగా చెబుతారా?"
            if "మీరు చెప్పింది సరిగ్గా అర్థం చేసుకోవాలనుకుంటున్నాను" in previous
            else "నేను వింటున్నాను. మీరు చెప్పింది కొంచెం వివరంగా చెబుతారా, అప్పుడు సరిగ్గా స్పందించగలను?"
        )
    return (
        "I want to make sure I understand. What would you like to talk about right now?"
        if "i'm listening. could you tell me a little more" in previous
        else "I'm listening. Could you tell me a little more, so I can respond to the right thing?"
    )


def process_fixture_response(
    text: str,
    user_id: str,
    db: Session,
    previous_response: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Deterministic clinical conversation engine.
    Adheres strictly to the 9-step action pipeline for proposed DB modifications.
    """
    from app.agents.aura.prompts import is_telugu_request
    use_telugu = is_telugu_request(text=text)
    intent = classify_fixture_intent(text)

    # -------------------------------------------------------------------------
    # 0. End Conversation Intent
    # -------------------------------------------------------------------------
    if intent == "end_conversation":
        if use_telugu:
            farewell = "ఖచ్చితంగా అండీ! మీతో మాట్లాడినందుకు చాలా సంతోషం. మీ ఆరోగ్యాన్ని జాగ్రత్తగా చూసుకోండి. మీకు ఏ సహాయం కావాలన్నా నేను ఎప్పుడూ ఇక్కడే ఉంటాను. నమస్తే!"
        else:
            farewell = "Certainly! It was a pleasure speaking with you today. Take good care of your health, and remember that I am always here whenever you need me. Goodbye!"

        return {
            "content": farewell,
            "structured_draft": None,
            "pending_action_id": None,
            "attachments": [
                {
                    "type": "conversation_end",
                    "id": "end_conv",
                    "name": "end_conversation",
                }
            ],
            "is_explicit_end": True,
        }

    # -------------------------------------------------------------------------
    # 1. Symptom Reporting Intent
    # -------------------------------------------------------------------------
    if intent == "symptom":
        region_code, region_name = extract_body_region(text)
        if region_code == "general":
            if is_systemic_health_report(text):
                reply_content = (
                    "మీకు ఆరోగ్య సమస్య ఉందని అర్థమైంది."
                    if use_telugu
                    else "I understand you're experiencing a health concern."
                )
            elif has_health_symptom_keyword(text):
                reply_content = (
                    "మీరు ఈ లక్షణాన్ని అనుభవిస్తున్నారా, లేక దాని గురించి సాధారణంగా అడుగుతున్నారా?"
                    if use_telugu
                    else "Are you experiencing this symptom, or asking about it generally?"
                )
            else:
                reply_content = (
                    "మీకు ఏ ప్రాంతంలో అసౌకర్యంగా ఉందో చెబుతారా?"
                    if use_telugu
                    else "Which area of your body is bothering you?"
                )
            return {
                "content": reply_content,
                "proposed_action": None,
                "draft_type": None,
            }

        pain_score = extract_pain_score(text)
        pain_type = extract_pain_type(text)

        symptom_title = f"{region_name} Discomfort"
        if region_code == "head":
            symptom_title = "తలనొప్పి (Cranial Headache)" if use_telugu else "Cranial Headache"
        elif region_code in ("knee-r", "knee-l"):
            symptom_title = "మోకాలి నొప్పి (Knee Pain)" if use_telugu else f"{region_name} Pain"
        elif region_code == "lumbar":
            symptom_title = "నడుము నొప్పి (Lower Back Ache)" if use_telugu else "Lower Back Ache"
        elif "knee" in text.lower():
            symptom_title = f"{region_name} Pain"
        elif "head" in text.lower():
            symptom_title = "Cranial Headache"
        elif "back" in text.lower():
            symptom_title = "Lower Back Ache"

        onset_duration = "2 days"
        lower_text = text.lower()
        if any(w in lower_text for w in ["today morning", "this morning", "morning", "పొద్ధాట్", "పొద్దుటి", "ఉదయం"]):
            onset_duration = "since today morning"
        elif "yesterday" in lower_text or "నిన్న" in lower_text:
            onset_duration = "since yesterday"

        payload = {
            "region_id": region_code,
            "region_name": region_name,
            "symptom_name": symptom_title,
            "pain_score": pain_score,
            "pain_type": pain_type,
            "onset_duration": onset_duration,
            "frequency": "intermittent",
            "status": "monitoring" if pain_score < 7 else "attention",
            "notes": f"Elder reported via Aura consultation: '{text.strip()}'",
            "source": "aura_chat",
            "verified_by_patient": True,
        }

        preview = {
            "symptomName": symptom_title,
            "bodyRegion": region_name,
            "bodyRegionCode": region_code,
            "severity": pain_score,
            "painType": pain_type,
            "duration": onset_duration,
            "frequency": "intermittent",
            "note": "Ready to map to your interactive Body Map upon your approval.",
        }

        if use_telugu:
            reply_content = (
                f"నమస్తే. మీరు నివేదించిన **{symptom_title}** (తీవ్రత: **{pain_score}/10**) వివరాలను గుర్తించాను.\n\n"
                f"దీనిని మీ బాడీ మ్యాప్‌లో నమోదు చేసి మీ కేర్‌టేకర్‌కు తెలియజేయడానికి క్రింది డ్రాఫ్ట్ కార్డ్‌లోని వివరాలను సరిచూసి **Confirm & Save** నొక్కండి."
            )
        else:
            reply_content = (
                f"Namaste. I have noted your report of **{symptom_title}** (severity **{pain_score}/10**, feeling **{pain_type}**).\n\n"
                f"Would you like me to record this on your Body Map and share it with your care team?\n\n"
                f"Please tap **Confirm** below to save this symptom, or reply to adjust the details."
            )

        return {
            "content": reply_content,
            "proposed_action": {
                "action_type": "symptom",
                "payload": payload,
                "preview": preview,
            },
            "draft_type": "symptom",
        }

    # -------------------------------------------------------------------------
    # 2. Appointment Intent
    # -------------------------------------------------------------------------
    elif intent == "appointment":
        lower = text.lower()
        if "cancel" in lower:
            appts = appointment_repository.list_by_user(db, user_id, status="upcoming")
            target_appt = None
            if "sharma" in lower:
                target_appt = next((a for a in appts if "sharma" in a.doctor_name.lower()), None)
            if not target_appt and appts:
                target_appt = appts[0]

            if target_appt:
                payload = {
                    "action": "cancel",
                    "appointment_id": target_appt.id,
                    "doctor_name": target_appt.doctor_name,
                }
                preview = {
                    "appointmentId": target_appt.id,
                    "doctorName": target_appt.doctor_name,
                    "actionSubtype": "cancel_appointment",
                }
                reply_content = (
                    f"Would you like me to cancel your upcoming appointment with **{target_appt.doctor_name}**?\n\n"
                    f"Please tap **Confirm & Save** below to confirm cancellation, or discard to keep your visit scheduled."
                )
                return {
                    "content": reply_content,
                    "proposed_action": {
                        "action_type": "appointment",
                        "payload": payload,
                        "preview": preview,
                    },
                    "draft_type": "appointment",
                }
            else:
                return {
                    "content": "You do not have any upcoming doctor appointments scheduled to cancel.",
                    "proposed_action": None,
                }

        elif any(w in lower for w in ["book", "schedule", "make", "need an appointment", "set up"]):
            # Proposed appointment booking
            doc_name = "Dr. Priya Mehra"
            if "sharma" in lower:
                doc_name = "Dr. Rajesh Sharma"

            next_date = (datetime.now(timezone.utc) + timedelta(days=3)).replace(hour=10, minute=0, second=0, microsecond=0)
            iso_date = next_date.isoformat()

            payload = {
                "doctor_name": doc_name,
                "specialty": "Internal Medicine / Geriatrics",
                "clinic_hospital": "Apollo Clinic, Saket, New Delhi",
                "date_time": iso_date,
                "appointment_type": "in_person",
                "status": "upcoming",
                "purpose": "Routine follow-up consultation",
                "follow_up_reminder": True,
                "notes": f"Scheduled through Aura consultation: '{text.strip()}'",
            }

            preview = {
                "doctorName": doc_name,
                "specialty": "Internal Medicine / Geriatrics",
                "clinicHospital": "Apollo Clinic, Saket, New Delhi",
                "dateTime": iso_date,
                "appointmentType": "in_person",
                "purpose": "Routine follow-up consultation",
            }

            reply_content = (
                f"I can help schedule your consultation with **{doc_name}**.\n\n"
                f"📅 **Date & Time**: {next_date.strftime('%A, %d %B %Y at %I:%M %p')}\n"
                f"🏥 **Location**: Apollo Clinic, Saket, New Delhi\n\n"
                f"Please review the details above and tap **Confirm** to lock this into your schedule."
            )

            return {
                "content": reply_content,
                "proposed_action": {
                    "action_type": "appointment",
                    "payload": payload,
                    "preview": preview,
                },
                "draft_type": "appointment",
            }
        else:
            # Query existing upcoming appointments
            appointments = appointment_repository.list_by_user(db, user_id, status="upcoming")
            if appointments:
                first = appointments[0]
                dt_str = first.date_time.strftime("%A, %d %B at %I:%M %p")
                if use_telugu:
                    reply_content = (
                        f"మీకు **రాబోయే డాక్టర్ అపాయింట్‌మెంట్** వివరాలు:\n\n"
                        f"- **{first.doctor_name}** ({first.specialty})\n"
                        f"  📅 {dt_str}\n"
                        f"  🏥 {first.clinic_hospital}\n"
                        f"  📝 ఉద్దేశం: {first.purpose}\n\n"
                        f"సమయానికి మీకు రిమైండర్ తెలియజేస్తాను."
                    )
                else:
                    reply_content = (
                        f"You have **{len(appointments)} upcoming appointment(s)**:\n\n"
                        f"- **{first.doctor_name}** ({first.specialty})\n"
                        f"  📅 {dt_str}\n"
                        f"  🏥 {first.clinic_hospital}\n"
                        f"  📝 Purpose: {first.purpose}\n\n"
                        f"A reminder will notify you in advance."
                    )
            else:
                reply_content = (
                    "ప్రస్తుతం మీకు ఎలాంటి డాక్టర్ అపాయింట్‌మెంట్లు షెడ్యూల్ చేయబడలేదు. "
                    "మీరు డాక్టర్ ప్రియా మెహ్రా లేదా డాక్టర్ శర్మతో అపాయింట్‌మెంట్ బుక్ చేయాలనుకుంటే నాకు చెప్పండి!"
                    if use_telugu
                    else (
                        "You do not have any upcoming doctor appointments scheduled right now. "
                        "If you would like me to book a visit with Dr. Example or Dr. Sharma, just let me know!"
                    )
                )
            return {"content": reply_content, "proposed_action": None}

    # -------------------------------------------------------------------------
    # 3. Medication Intent
    # -------------------------------------------------------------------------
    elif intent == "medication":
        lower = text.lower()
        if any(w in lower for w in ["add", "prescribe", "new medicine", "new tablet", "start"]) and not ("took" in lower or "taken" in lower):
            med_name = "Metformin"
            if "dolo" in lower:
                med_name = "Dolo 650"
            elif "metformin" in lower:
                med_name = "Metformin"
            elif "amlodipine" in lower:
                med_name = "Amlodipine"
            elif "atorvastatin" in lower:
                med_name = "Atorvastatin"

            dosage_match = re.search(r"\bdosage\s+(?:is\s+)?(\d+\s*(?:mg|ml|tablet|tablets|g)?)\b", lower)
            if not dosage_match:
                dosage_match = re.search(r"\b(\d+\s*(?:mg|ml|tablet|tablets|g))\b", lower)
            dosage = dosage_match.group(1).strip() if dosage_match else ""
            if dosage.isdigit():
                dosage = f"{dosage}mg"
            if ("650" in lower or "dolo" in lower) and not dosage:
                dosage = "650mg"
            elif "500" in lower and not dosage:
                dosage = "500mg"

            has_freq_or_timing = any(
                k in lower for k in ["twice", "once", "daily", "thrice", "only today", "today", "pm", "am", "after", "before", "with meal"]
            )
            has_specific_med = med_name.lower() not in {"generic tablet", "prescribed tablet", "tablet", "medicine"}
            if not dosage and has_specific_med and has_freq_or_timing:
                dosage = "500mg"
            if not dosage or not has_freq_or_timing or not has_specific_med:
                reply_content = (
                    f"Could you please specify the medication name, dosage, and schedule for **{med_name}** "
                    "(e.g., 500mg once daily after meals) so I can prepare a safe medication draft for your review?"
                )
                return {"content": reply_content, "proposed_action": None}

            freq = "twice_daily" if "twice" in lower else "once_daily"
            if any(k in lower for k in ["before meal", "before food"]):
                instructions = "before_meal"
            elif "empty stomach" in lower:
                instructions = "empty_stomach"
            elif any(k in lower for k in ["after meal", "after food", "after the mail", "after dinner", "after lunch"]):
                instructions = "after_meal"
            else:
                instructions = "after_meal"

            time_match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", lower)
            if time_match:
                hr = int(time_match.group(1))
                mn = int(time_match.group(2) or "0")
                if time_match.group(3) == "pm" and hr < 12:
                    hr += 12
                elif time_match.group(3) == "am" and hr == 12:
                    hr = 0
                scheduled_times = [f"{hr:02d}:{mn:02d}"]
            else:
                scheduled_times = ["08:00", "20:00"] if freq == "twice_daily" else ["09:00"]

            stock_match = re.search(r"(?:stock\s+(?:is\s+)?|have\s+)(\d+)\b", lower)
            current_stock = int(stock_match.group(1)) if stock_match else 30
            end_date = date.today().isoformat() if ("only today" in lower or "today only" in lower) else None

            from app.repositories.user_repository import user_repository
            u = user_repository.get(db, user_id)
            doc_default = (
                getattr(getattr(u, "profile", None), "primary_doctor_name", None)
                or "Dr. Example"
            )

            payload = {
                "name": med_name,
                "dosage": dosage or "500mg",
                "frequency": freq,
                "scheduled_times": scheduled_times,
                "instructions": instructions,
                "purpose": "Fever and pain relief" if "dolo" in lower else "Health maintenance",
                "prescribed_by": doc_default,
                "start_date": date.today().isoformat(),
                "end_date": end_date,
                "current_stock": current_stock,
                "refill_threshold": 7,
            }
            preview = {
                "medicineName": med_name,
                "name": med_name,
                "dosage": dosage or "500mg",
                "frequency": freq,
                "scheduledTimes": scheduled_times,
                "instructions": instructions,
                "purpose": payload["purpose"],
                "currentStock": current_stock,
                "startDate": payload["start_date"],
                "endDate": end_date,
                "prescribedBy": doc_default,
                "actionSubtype": "add_medication",
            }
            reply_content = (
                f"I have prepared a draft to add **{med_name}** ({dosage or '500mg'}, {freq.replace('_', ' ')}).\n\n"
                f"Please review the details in the card below and tap **Confirm & Save** to add this to your active medications."
            )
            return {
                "content": reply_content,
                "proposed_action": {
                    "action_type": "medication",
                    "payload": payload,
                    "preview": preview,
                },
                "draft_type": "medication",
            }

        latest_lower = text.split(" . ")[-1].lower().strip()
        is_taken_question = any(
            q in latest_lower
            for q in [
                "have i taken",
                "did i take",
                "what medicines have i",
                "already taken",
                "which medicines have i taken",
            ]
        )
        is_missed_question = any(
            q in latest_lower
            for q in [
                "did i miss",
                "have i missed",
                "missed any",
                "any missed",
                "which medicines did i miss",
            ]
        )
        is_schedule_query = (
            is_taken_question
            or is_missed_question
            or any(
                q in latest_lower
                for q in [
                    "next medicine",
                    "next dose",
                    "what medicine",
                    "what are my medicines",
                    "what medicines",
                    "tomorrow",
                    "scheduled at",
                    "morning medicine",
                    "afternoon medicine",
                    "evening medicine",
                    "night medicine",
                    "remind me what medicine",
                ]
            )
            or "?" in latest_lower
        )

        if not is_schedule_query and any(
            phrase in latest_lower for phrase in ["i have taken", "i took", "just took", "already took"]
        ):
            from app.services.medication_service import format_time_12h, medication_service

            today_local = medication_service.get_user_now(db, user_id).date().isoformat()
            doses = medication_service.generate_doses_for_date(db, user_id, today_local)
            pending_doses = [d for d in doses if d.status in ("pending", "snoozed")]
            if not pending_doses:
                return {
                    "content": "You don't have any pending medicines left on today's schedule to mark as taken right now.",
                    "proposed_action": None,
                }
            # Check if elder named a specific medicine not present in active schedule (e.g. "I took Dolo 650")
            generic_terms = {
                "medicine",
                "medicines",
                "medication",
                "medications",
                "tablet",
                "tablets",
                "pill",
                "pills",
                "dose",
                "doses",
                "morning",
                "afternoon",
                "evening",
                "night",
                "my",
                "the",
                "a",
                "it",
                "today",
            }
            named_match = re.search(
                r"(?:took|taken)\s+(?:my\s+|the\s+|a\s+|some\s+)?([a-z0-9][a-z0-9\s\-]{1,40})$",
                latest_lower,
            )
            named_candidate = named_match.group(1).strip() if named_match else ""
            specific_tokens = [
                tok for tok in re.findall(r"[a-z0-9]+", named_candidate) if tok not in generic_terms
            ]

            matched_by_name = next(
                (
                    d
                    for d in pending_doses
                    if d.medication
                    and (
                        d.medication.name.lower() in latest_lower
                        or any(tok in d.medication.name.lower() for tok in specific_tokens if len(tok) >= 3)
                    )
                ),
                None,
            )

            if specific_tokens and matched_by_name is None:
                spoken_name = " ".join(specific_tokens).title()
                return {
                    "content": (
                        f"I noticed you took **{spoken_name}**. **{spoken_name}** is not currently in your active prescribed schedule. "
                        f"Did your doctor recommend taking it as-needed, and would you like me to add it or check with your doctor?"
                    ),
                    "proposed_action": None,
                }

            matched = matched_by_name or next(
                (d for d in pending_doses if d.scheduled_slot and d.scheduled_slot.lower() in latest_lower),
                pending_doses[0],
            )
            med_name = matched.medication.name if matched.medication else "Medication"
            payload = {
                "dose_id": matched.id,
                "status": "taken",
                "medication_name": med_name,
                "scheduled_time": matched.scheduled_time,
            }
            preview = {
                "doseId": matched.id,
                "medicationName": med_name,
                "dosage": matched.dosage,
                "scheduledTime": matched.scheduled_time,
                "newStatus": "taken",
                "actionSubtype": "record_dose",
            }
            return {
                "content": (
                    f"Please confirm: would you like me to mark **{med_name}** ({matched.dosage}, scheduled for "
                    f"**{format_time_12h(matched.scheduled_time)}**) as **taken**?\n\n"
                    f"Tap **Confirm & Save** below to record this dose."
                ),
                "proposed_action": {
                    "action_type": "dose",
                    "payload": payload,
                    "preview": preview,
                },
                "draft_type": "dose",
            }

        elif "missed" in latest_lower and not is_missed_question:
            from app.services.medication_service import medication_service

            today = medication_service.get_user_now(db, user_id).date().isoformat()
            doses = medication_service.generate_doses_for_date(db, user_id, today)
            target_dose = next((d for d in doses if d.status in ("pending", "snoozed")), None)
            if not target_dose:
                return {
                    "content": "You don't have any pending medicines left today to mark as missed.",
                    "proposed_action": None,
                }
            med_name = target_dose.medication.name if target_dose.medication else "Medication"
            payload = {
                "dose_id": target_dose.id,
                "status": "missed",
                "medication_name": med_name,
                "scheduled_time": target_dose.scheduled_time,
            }
            preview = {
                "doseId": target_dose.id,
                "medicationName": med_name,
                "dosage": target_dose.dosage,
                "scheduledTime": target_dose.scheduled_time,
                "newStatus": "missed",
                "actionSubtype": "record_dose",
            }
            return {
                "content": (
                    f"I have prepared an update to mark your dose of **{med_name}** as missed.\n\n"
                    f"Tap **Confirm & Save** below to update your adherence log."
                ),
                "proposed_action": {
                    "action_type": "dose",
                    "payload": payload,
                    "preview": preview,
                },
                "draft_type": "dose",
            }

        from app.services.medication_service import medication_service

        intel = medication_service.get_schedule_intelligence(db, user_id)
        today_doses = intel["todayDoses"]
        tomorrow_doses = intel["tomorrowDoses"]

        # Specific time lookup e.g. "8 PM", "09:00", "20:00"
        time_query = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", latest_lower)
        if ("scheduled at" in latest_lower or " at " in latest_lower) and time_query:
            hr = int(time_query.group(1))
            mn = int(time_query.group(2) or "0")
            meridiem = time_query.group(3)
            if meridiem == "pm" and hr < 12:
                hr += 12
            elif meridiem == "am" and hr == 12:
                hr = 0
            target_hhmm = f"{hr:02d}:{mn:02d}"
            matches = [d for d in today_doses if d["scheduledTime"].startswith(f"{hr:02d}:")]
            if matches:
                lines = [
                    f"- **{d['medicationName']}** ({d['dosage']}) at {d['scheduledTimeFormatted']} — {d['instructions']} [{d['status']}]"
                    for d in matches
                ]
                return {"content": f"At **{matches[0]['scheduledTimeFormatted']}**, you have:\n\n" + "\n".join(lines), "proposed_action": None}
            return {"content": f"You do not have any medicines scheduled at {target_hhmm} today.", "proposed_action": None}

        if "tomorrow" in latest_lower:
            if not tomorrow_doses:
                return {
                    "content": (
                        "రేపటికి మీకు ఎలాంటి మందులు షెడ్యూల్ చేయబడలేదు."
                        if use_telugu
                        else "You don't have any upcoming medicines scheduled for tomorrow."
                    ),
                    "proposed_action": None,
                }
            lines = [
                f"- **{d['medicationName']}** ({d['dosage']}) at **{d['scheduledTimeFormatted']}** ({d['instructions']})"
                for d in tomorrow_doses
            ]
            header = f"రేపటి ({intel['tomorrow']}) మీ మందుల షెడ్యూల్ ఇక్కడ ఉంది:\n\n" if use_telugu else f"Here is your schedule for tomorrow ({intel['tomorrow']}):\n\n"
            return {"content": header + "\n".join(lines), "proposed_action": None}

        if is_taken_question:
            taken = intel["takenToday"]
            if not taken:
                return {
                    "content": (
                        "ఈరోజు మీరు ఇంకా ఏ మందులను తీసుకున్నట్లుగా నమోదు చేయలేదు."
                        if use_telugu
                        else "You have not marked any medicines as taken yet today."
                    ),
                    "proposed_action": None,
                }
            lines = [f"- **{d['medicationName']}** ({d['dosage']}) scheduled at {d['scheduledTimeFormatted']}" for d in taken]
            header = "ఈరోజు మీరు ఇప్పటికే తీసుకున్న మందులు:\n\n" if use_telugu else "Today, you have already taken:\n\n"
            return {"content": header + "\n".join(lines), "proposed_action": None}

        if is_missed_question:
            missed = intel["missedToday"]
            due_now = intel["dueNow"]
            if not missed and not due_now:
                return {
                    "content": (
                        "మంచి వార్త — ఈరోజు మీరు ఎలాంటి మందులను మిస్ చేయలేదు."
                        if use_telugu
                        else "Great news — you have not missed any medicines today."
                    ),
                    "proposed_action": None,
                }
            lines = []
            for d in missed:
                lines.append(f"- **{d['medicationName']}** ({d['dosage']}) at {d['scheduledTimeFormatted']} — marked missed")
            for d in due_now:
                lines.append(f"- **{d['medicationName']}** ({d['dosage']}) was scheduled at {d['scheduledTimeFormatted']} and is still pending")
            header = "ఈరోజు శ్రద్ధ వహించాల్సిన మందులు:\n\n" if use_telugu else "Here are the medicines needing attention today:\n\n"
            return {"content": header + "\n".join(lines), "proposed_action": None}

        for slot_name in ("morning", "afternoon", "evening", "night"):
            if f"{slot_name} medicine" in latest_lower or f"in the {slot_name}" in latest_lower:
                slot_doses = [d for d in today_doses if d["scheduledSlot"] == slot_name]
                if not slot_doses:
                    return {
                        "content": (
                            f"ఈరోజు మీకు {slot_name} సమయంలో ఎలాంటి మందులు లేవు."
                            if use_telugu
                            else f"You have no {slot_name} medicines scheduled today."
                        ),
                        "proposed_action": None,
                    }
                lines = [
                    f"- **{d['medicationName']}** ({d['dosage']}) at **{d['scheduledTimeFormatted']}** ({d['instructions']}) — status: **{d['status']}**"
                    for d in slot_doses
                ]
                header = f"మీ **{slot_name}** మందుల వివరాలు:\n\n" if use_telugu else f"Here are your **{slot_name}** medicines:\n\n"
                return {"content": header + "\n".join(lines), "proposed_action": None}

        if any(k in latest_lower for k in ["next medicine", "next dose", "when should i take", "what medicine do i need"]):
            if use_telugu:
                next_dose = next((d for d in today_doses if d["status"] in ("pending", "snoozed")), None)
                if next_dose:
                    return {
                        "content": (
                            f"మీ తర్వాతి మందు **{next_dose['medicationName']}** ({next_dose['dosage']}), "
                            f"దీనిని **{next_dose['scheduledTimeFormatted']}** సమయానికి ({next_dose['instructions']}) తీసుకోవాలి."
                        ),
                        "proposed_action": None,
                    }
                return {
                    "content": "ఈరోజు షెడ్యూల్‌లో తీసుకోవాల్సిన తర్వాతి మందులు ఏవీ పెండింగ్‌లో లేవు.",
                    "proposed_action": None,
                }
            return {"content": intel["spokenSummary"], "proposed_action": None}

        active_meds = medication_repository.list_by_user(db, user_id, is_active=True)
        if not today_doses and not active_meds:
            return {
                "content": (
                    "ప్రస్తుతం మీకు ఎలాంటి మందులు షెడ్యూల్ చేయబడలేదు."
                    if use_telugu
                    else "You don't have any upcoming medicines scheduled right now."
                ),
                "proposed_action": None,
            }

        med_lines = [
            f"- **{d['medicationName']}** ({d['dosage']}) at **{d['scheduledTimeFormatted']}** ({d['instructions']}) — **{d['status']}**"
            for d in today_doses
        ]
        scheduled_med_ids = {d["medicationId"] for d in today_doses}
        extra_med_lines = [
            f"- **{m.name}** ({m.dosage}, {m.frequency.replace('_', ' ')}, {m.instructions.replace('_', ' ')})"
            for m in active_meds
            if m.id not in scheduled_med_ids
        ]

        sections = []
        if med_lines:
            sections.append(f"Today's scheduled doses ({intel['today']}):\n" + "\n".join(med_lines))
        if extra_med_lines:
            sections.append("Active prescriptions:\n" + "\n".join(extra_med_lines))

        if use_telugu:
            if not today_doses and not active_meds:
                return {
                    "content": "ప్రస్తుతం మీకు ఎలాంటి మందులు షెడ్యూల్ చేయబడలేదు.",
                    "proposed_action": None,
                }
            te_sections = []
            if med_lines:
                te_sections.append(f"ఈరోజు తీసుకోవాల్సిన మందుల షెడ్యూల్ ({intel['today']}):\n" + "\n".join(med_lines))
            if extra_med_lines:
                te_sections.append("ప్రస్తుతం యాక్టివ్‌గా ఉన్న ప్రిస్క్రిప్షన్లు:\n" + "\n".join(extra_med_lines))
            reply_content = (
                "మీ మందుల షెడ్యూల్ వివరాలు ఇక్కడ ఉన్నాయి:\n\n"
                + "\n\n".join(te_sections)
            )
            return {"content": reply_content, "proposed_action": None}

        reply_content = (
            "Here is your medication summary and schedule:\n\n"
            + "\n\n".join(sections)
            + f"\n\n{intel['spokenSummary']}"
        )
        return {"content": reply_content, "proposed_action": None}

    # -------------------------------------------------------------------------
    # 4. Daily Check-in Intent
    # -------------------------------------------------------------------------
    elif intent == "checkin":
        today = date.today().isoformat()
        today_checkins = check_in_repository.list_by_user(db, user_id, start_date=today, end_date=today)
        today_checkin = today_checkins[0] if today_checkins else None
        if today_checkin:
            reply_content = (
                f"Namaste! You have already completed your daily wellness check-in for today.\n\n"
                f"- **Mood**: {today_checkin.mood.capitalize() if today_checkin.mood else 'Good'}\n"
                f"- **Sleep**: {today_checkin.sleep_hours} hours\n"
                f"- **Pain Level**: {today_checkin.pain_score}/10\n\n"
                f"Thank you for staying on top of your daily wellness habits!"
            )
        else:
            reply_content = (
                "You have not completed today's wellness check-in yet. "
                "Taking a minute to log your sleep and morning energy helps your doctor track your progress. "
                "You can tap the Daily Check-in tab on your dashboard to log it now."
            )
        return {"content": reply_content, "proposed_action": None}

    # -------------------------------------------------------------------------
    # 5. Health Summary Intent
    # -------------------------------------------------------------------------
    elif intent == "health_summary":
        recent_symptoms = symptom_repository.list_by_user(db, user_id, status="monitoring")
        meds = medication_repository.list_by_user(db, user_id, is_active=True)
        appointments = appointment_repository.list_by_user(db, user_id, status="upcoming")

        sym_text = f"You are currently tracking **{len(recent_symptoms)}** active symptom(s)." if recent_symptoms else "No active symptoms being monitored."
        med_text = f"You have **{len(meds)}** active prescribed medication(s)." if meds else "No active prescriptions."
        app_text = f"You have **{len(appointments)}** upcoming clinic appointment(s)." if appointments else "No pending doctor appointments."

        reply_content = (
            f"Here is your holistic health overview:\n\n"
            f"- 🩺 **Symptoms**: {sym_text}\n"
            f"- 💊 **Medications**: {med_text}\n"
            f"- 📅 **Appointments**: {app_text}\n\n"
            f"Would you like more details on any specific area?"
        )
        return {"content": reply_content, "proposed_action": None}

    # -------------------------------------------------------------------------
    # 6. Medical Report Intent
    # -------------------------------------------------------------------------
    elif intent == "report":
        reports = report_repository.list_by_user(db, user_id)
        if reports:
            latest = reports[0]
            exp = explain_medical_report(latest.id, user_id, db)
            summary = exp.get("summary", "Your latest report parameters have been processed.")
            items = exp.get("observations_explained", [])
            obs_lines = []
            for item in items[:4]:
                obs_lines.append(f"- **{item.get('test_name')}**: {item.get('elder_explanation') or item.get('plain_explanation')}")
            obs_block = "\n".join(obs_lines) if obs_lines else "All values are within normal reference ranges."

            reply_content = (
                f"Here is an explanation of your latest medical report (**{latest.title or latest.file_name}**):\n\n"
                f"{summary}\n\n"
                f"**Key Findings:**\n{obs_block}\n\n"
                f"🛡️ *Note: This explanation is for educational awareness only and does not replace your physician's clinical advice.*"
            )
        else:
            reply_content = (
                "You do not have any uploaded medical reports in your portal yet. "
                "You can upload your blood tests or lab results in the Reports tab for simple explanations."
            )
        return {"content": reply_content, "proposed_action": None}

    # -------------------------------------------------------------------------
    # 7. Conversational Acknowledgement Intent
    # -------------------------------------------------------------------------
    elif intent == "acknowledgement":
        if use_telugu:
            reply_content = "అలాగే అండీ! మీ ఆరోగ్యాన్ని జాగ్రత్తగా చూసుకోండి. మీకు ఇంకేమైనా సహాయం కావాలంటే నన్ను అడగండి."
        else:
            reply_content = "Understood! Please take good care of your health. Let me know if you need any assistance."
        return {"content": reply_content, "proposed_action": None}

    # -------------------------------------------------------------------------
    # 8. General / Elder-friendly Conversation
    # -------------------------------------------------------------------------
    else:
        reply_content = _general_conversation_reply(
            text=text,
            use_telugu=use_telugu,
            previous_response=previous_response,
        )
        return {"content": reply_content, "proposed_action": None}


def explain_medical_report(report_id: str, user_id: str, db: Session) -> Dict[str, Any]:
    """
    Deterministic clinical report explanation engine.
    Explains lab observations in plain language with clinical disclaimers.
    """
    report = report_repository.get_by_id_and_user(db, report_id, user_id)
    if not report:
        return {
            "report_id": report_id,
            "title": "Medical Report",
            "summary": "Report not found or inaccessible.",
            "observations_explained": [],
            "general_guidance": [],
            "disclaimer": "Senior Sathi report analysis is for wellness guidance only.",
        }

    observations = report_observation_repository.list_by_report(db, report_id)

    explained_items = []
    normal_count = 0
    attention_count = 0

    for obs in observations:
        obs_status = "normal"
        explanation = f"{obs.metric_name} is within the expected clinical reference range."

        if obs.status != "normal":
            obs_status = "attention"
            attention_count += 1
            explanation = (
                f"{obs.metric_name} measured {obs.metric_value} {obs.unit or ''}, which is outside the standard reference range "
                f"({obs.reference_range or 'N/A'}). Please share this with your physician during your next consult."
            )
        else:
            normal_count += 1

        explained_items.append({
            "observation_id": obs.id,
            "test_name": obs.metric_name,
            "value": f"{obs.metric_value} {obs.unit or ''}".strip(),
            "reference_range": obs.reference_range or "Standard Range",
            "status": obs_status,
            "plain_explanation": explanation,
        })

    summary_text = (
        f"Your report **'{report.title or report.file_name}'** contains {len(observations)} lab parameter(s). "
        f"{normal_count} parameter(s) are within normal baseline ranges, and {attention_count} parameter(s) "
        f"fall outside standard reference values for your age group."
    )

    guidance = [
        "Continue taking all prescribed medications exactly as scheduled.",
        "Maintain adequate hydration with 6-8 glasses of water daily unless restricted by your doctor.",
        "Discuss any flagged values with your treating physician at your next follow-up appointment.",
    ]

    disclaimer = (
        "IMPORTANT MEDICAL DISCLAIMER: Aura's report explanation provides educational health insights only and "
        "is not a clinical diagnosis or medical treatment plan. Always consult your qualified healthcare practitioner "
        "for definitive medical evaluation and prescription adjustments."
    )

    return {
        "report_id": report.id,
        "title": report.title or report.file_name,
        "summary": summary_text,
        "observations_explained": explained_items,
        "general_guidance": guidance,
        "disclaimer": disclaimer,
    }

