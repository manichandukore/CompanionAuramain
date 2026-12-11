"""
Aura Intent Classifier.
Recognizes 25 distinct elder healthcare intents using Groq LLM or deterministic pattern matching.
"""
import re
from typing import Any, Dict, Optional, Tuple
from app.agents.aura.llm_client import groq_client
from app.agents.aura.prompts import INTENT_CLASSIFICATION_SYSTEM_PROMPT

INTENT_CATEGORIES = [
    "greeting",
    "general_conversation",
    "add_medication",
    "update_medication",
    "delete_medication",
    "get_medications",
    "medication_reminder",
    "record_medication_dose",
    "record_symptom",
    "update_symptom",
    "get_body_map",
    "create_appointment",
    "update_appointment",
    "cancel_appointment",
    "get_appointments",
    "upload_medical_report",
    "get_medical_reports",
    "explain_medical_report",
    "daily_checkin",
    "get_checkin_history",
    "get_dashboard_summary",
    "analytics_query",
    "emergency_contact_management",
    "emergency_sos",
    "navigate_screen",
    "end_conversation",
    "unknown",
]


class IntentClassifier:
    """
    Classifies user messages into structured intents with robust support for natural elder language.
    """

    @staticmethod
    def classify_rule_based(text: str) -> Tuple[str, float, Dict[str, Any]]:
        s = text.lower().strip()

        # 0. Explicit Conversation Ending (Telugu & English)
        # Guard: Never treat medical/reminder/symptom requests (e.g. "stop my medicine reminder") as end_conversation
        has_medical_or_reminder_context = any(
            w in s
            for w in [
                "medicine",
                "medicines",
                "medication",
                "medications",
                "tablet",
                "tablets",
                "pill",
                "pills",
                "reminder",
                "reminders",
                "alert",
                "pain",
                "dose",
                "doses",
                "appointment",
                "report",
                "dolo",
                "metformin",
                "bp",
                "sugar",
                "mandulu",
                "noppi",
            ]
        )
        if not has_medical_or_reminder_context:
            is_explicit_end = any(
                w in s
                for w in [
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
            )
            if is_explicit_end:
                return "end_conversation", 0.96, {"farewell": text}

        # 1. Navigation intents
        if any(w in s for w in ["open my medicine", "go to medication", "show medicine page", "show medicine screen", "take me to my medicines", "take me to medications"]):
            return "navigate_screen", 0.95, {"screen": "/medications"}
        if any(w in s for w in ["open body map", "show body map", "go to body map", "take me to my body map", "take me to body map", "show me body map"]):
            return "navigate_screen", 0.95, {"screen": "/body-map"}
        if any(w in s for w in ["open appointments", "go to appointment", "show appointment page", "take me to appointments"]):
            return "navigate_screen", 0.95, {"screen": "/appointments"}
        if any(w in s for w in ["open reports", "go to report", "show reports page", "take me to reports"]):
            return "navigate_screen", 0.95, {"screen": "/reports"}
        if any(w in s for w in ["open dashboard", "go to dashboard", "show home", "take me to dashboard", "take me home"]):
            return "navigate_screen", 0.95, {"screen": "/dashboard"}
        if any(w in s for w in ["open checkin", "open check in", "go to check in", "take me to check in"]):
            return "navigate_screen", 0.95, {"screen": "/check-in"}
        if any(w in s for w in ["open emergency", "emergency contacts page", "take me to emergency"]):
            return "navigate_screen", 0.95, {"screen": "/emergency"}

        # 2. Emergency SOS
        if any(w in s for w in ["sos", "help me emergency", "trigger emergency", "panic alert"]):
            return "emergency_sos", 0.95, {}

        # 3. Emergency Contacts
        if any(w in s for w in ["emergency contact", "caregiver number", "add emergency contact"]):
            if "add" in s:
                return "emergency_contact_management", 0.9, {"action": "add"}
            return "emergency_contact_management", 0.85, {"action": "get"}

        # 4. Medication Schedule Query vs Dose Recording
        is_schedule_question = any(
            q in s
            for q in [
                "next medicine",
                "what medicine",
                "what are my medicines",
                "did i take",
                "have i taken",
                "already taken",
                "missed any medicine",
                "missed medicine",
                "scheduled at",
                "tomorrow",
                "morning medicine",
                "evening medicine",
                "afternoon medicine",
                "night medicine",
                "remind me what medicine",
                "మందులు",
                "మాత్రలు",
                "మేడిసిన్",
                "మేడిసిను",
                "మేర్సిన్",
                "మెడిసిన్",
                "వేసుకోవాలి",
                "వేస్కోవాలి",
                "వేస్కాలి",
                "ఏమి వేసుకోవాలి",
                "ఎమేమ్",
            ]
        ) or ("?" in s and any(m in s for m in ["medicine", "medicines", "medication", "pill", "tablet", "dose", "మందు", "మాత్ర"]))
        if is_schedule_question:
            return "get_medications", 0.94, {}

        if any(
            w in s
            for w in [
                "missed my",
                "took my",
                "i have taken my medicine",
                "have taken my medicine",
                "taken my tablet",
                "taken my medicine",
                "skipped my",
                "recorded my dose",
                "వేసుకున్నాను",
                "వేస్కున్నాను",
                "తీసుకున్నాను",
            ]
        ):
            return "record_medication_dose", 0.92, {}

        # 5. Add Medication
        if re.search(r"\b(add|prescribe|new)\s+(medicine|tablet|pill|medication|dose|dolo)\b", s) or s.startswith("add dolo"):
            return "add_medication", 0.95, {}
        if "want to add a tablet" in s or "add a medicine" in s:
            return "add_medication", 0.95, {}

        # 6. Delete / Update Medication
        if any(w in s for w in ["stop taking", "discontinue medicine", "delete medication", "remove tablet"]):
            return "delete_medication", 0.9, {}
        if any(w in s for w in ["change dosage", "update medicine", "update dosage"]):
            return "update_medication", 0.9, {}

        # 7. Get Medications
        if any(w in s for w in ["my medicines", "show my medicines", "what medicines", "prescriptions", "pills today"]):
            return "get_medications", 0.9, {}

        # 8. Appointments - Cancel / Update / Create / Get
        if "cancel" in s and any(w in s for w in ["appointment", "visit", "consultation", "doctor"]):
            return "cancel_appointment", 0.95, {}
        if "reschedule" in s or ("change" in s and "appointment" in s):
            return "update_appointment", 0.9, {}
        if any(w in s for w in ["book appointment", "schedule visit", "new appointment", "consult doctor"]):
            return "create_appointment", 0.9, {}
        if any(
            w in s
            for w in [
                "next appointment",
                "when is my appointment",
                "doctor visit",
                "show appointments",
                "అపాయింట్",
                "అపాయింట్‌మెంట్",
                "అప్పరిన్మెంట్",
                "అప్పాయింట్మెంట్",
                "అపాయింట్మెంట్",
                "డాక్టర్",
                "డాక్టరు",
                "ఎప్పరుందే",
                "ఎప్పుడుంది",
            ]
        ):
            return "get_appointments", 0.92, {}

        # 9. Medical Reports
        if any(w in s for w in ["explain my report", "explain lab", "what does my test mean", "explain hba1c"]):
            return "explain_medical_report", 0.92, {}
        if any(w in s for w in ["show my report", "latest medical report", "blood test report", "my reports", "show lab"]):
            return "get_medical_reports", 0.9, {}
        if any(w in s for w in ["upload report", "scan report"]):
            return "upload_medical_report", 0.85, {}

        # 10. Symptoms & Body Map
        if any(
            w in s
            for w in [
                "hurting",
                "hurts",
                "pain",
                "ache",
                "swollen",
                "stiff",
                "discomfort",
                "sprain",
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
                "జలుబు",
                "నీరసం",
                "అలసట",
                "దగ్గు",
                "వికారం",
                "వాంతులు",
                "తుమ్ములు",
                "తల తిరగడం",
                "విరేచనాలు",
                "jalubu",
                "jalsubu",
                "jslubu",
                "nirasam",
                "neerasam",
                "alasata",
                "daggu",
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
            ]
        ):
            return "record_symptom", 0.9, {}
        if any(w in s for w in ["body map", "body regions", "show my aches"]):
            return "get_body_map", 0.88, {}

        # 11. Daily Check-in
        if any(w in s for w in ["check in today", "daily check-in", "record checkin", "feeling good today", "not feeling good today", "feeling bad today"]):
            return "daily_checkin", 0.88, {}
        if any(w in s for w in ["checkin history", "past checkins", "how was i feeling"]):
            return "get_checkin_history", 0.85, {}

        # 12. Dashboard & Analytics
        if any(w in s for w in ["dashboard", "health summary", "today overview", "health status"]):
            return "get_dashboard_summary", 0.88, {}
        if any(w in s for w in ["analytics", "trends", "adherence trend", "sleep trend", "pain trend"]):
            return "analytics_query", 0.88, {}

        # 13. Greeting
        if any(w in s for w in ["hi", "hello", "namaste", "good morning", "good evening", "hey"]):
            if len(s.split()) <= 4:
                return "greeting", 0.95, {}

        # 14. General Conversation
        if len(s.split()) > 0:
            return "general_conversation", 0.6, {}

        return "unknown", 0.1, {}

    @classmethod
    def classify(cls, text: str) -> Tuple[str, float, Dict[str, Any]]:
        # Always run rule-based classifier first
        intent, conf, entities = cls.classify_rule_based(text)
        if conf >= 0.85 or not groq_client.is_configured:
            return intent, conf, entities

        # If LLM is configured and rule confidence is low, verify with Groq
        try:
            messages = [
                {"role": "system", "content": INTENT_CLASSIFICATION_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ]
            resp = groq_client.chat_completion(messages, temperature=0.0, max_tokens=150)
            content = resp.get("content", "")
            import json
            parsed = json.loads(content)
            llm_intent = parsed.get("intent")
            if llm_intent in INTENT_CATEGORIES:
                return llm_intent, parsed.get("confidence", 0.8), parsed.get("entities", {})
        except Exception:
            pass

        return intent, conf, entities


intent_classifier = IntentClassifier()
