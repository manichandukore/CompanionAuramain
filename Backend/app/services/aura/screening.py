import logging
import re
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from app.repositories.reminder_repository import notification_repository

logger = logging.getLogger(__name__)

RED_FLAG_PATTERNS: Dict[str, List[str]] = {
    "cardiac": [
        r"\bchest\s+pain\b",
        r"\bchest\s+tightness\b",
        r"\bchest\s+pressure\b",
        r"\bchest\s+(hurts|burning|discomfort|ache)\b",
        r"\bpain\s+in\s+(my\s+|the\s+)?(heart|chest)\b",
        r"\bcrushing\s+(chest|pain)\b",
        r"\bheaviness\s+in\s+chest\b",
        r"\bheart\s+attack\b",
        r"\bheart\s*(pain|ache|hurts|hurting)\b",
        r"\bheart\b.{0,20}\b(pain|ache|hurts|hurting)\b",
        r"\b(pain|ache|hurts)\b.{0,20}\bheart\b",
        r"\bcardiac\s+(arrest|pain|emergency)\b",
        r"\bradiating\s+to\s+(left\s+)?arm\b",
        r"\bangina\b",
        r"గుండె.{0,15}(నొప్పి|పోటు|మంట|దడ|బరువు)",
        r"హార్ట్\s*(పెయిన్|అటాక్|నొప్పి)",
        r"ఛాతీ.{0,15}(నొప్పి|బరువు|మంట|పట్టే)",
        r"दिल.{0,10}दर्द|सीने.{0,10}दर्द|हार्ट\s*अटैक",
        r"இதய\s*வலி|நெஞ்சு\s*வலி",
        r"ಹೃದಯ\s*ನೋವು|ಎದೆ\s*ನೋವು",
        r"ഹൃദയ\s*വേദന|നെഞ്ച്\s*വേദന",
    ],
    "respiratory": [
        r"\bshortness\s+of\s+breath\b",
        r"\bshort\s+of\s+breath\b",
        r"\bcannot\s+breathe\b",
        r"\bcan't\s+breathe\b",
        r"\b(difficulty|trouble|hard|unable)\s+(in\s+|to\s+)?breath(e|ing)\b",
        r"\bstruggling\s+to\s+breathe\b",
        r"\bgasping\s+for\s+air\b",
        r"\bsevere\s+breathlessness\b",
        r"\bbreathless\b",
        r"\bchoking\b",
        r"(శ్వాస|ఊపిరి|గాలి).{0,15}(ఆడడం|ఆడటం|అందడం|తీసుకోవడం).{0,10}లేదు",
        r"(శ్వాస|ఊపిరి).{0,12}(ఇబ్బంది|కష్టం)",
        r"సాంస్\s*నహీं|सांस\s*नहीं|மூச்சு\s*திணறல்",
    ],
    "stroke": [
        r"\bface\s+droop(ing)?\b",
        r"\bfacial\s+droop(ing)?\b",
        r"\barm\s+weakness\b",
        r"\bslurred\s+speech\b",
        r"\bdifficulty\s+speaking\b",
        r"\bcannot\s+speak\b",
        r"\bsudden\s+confusion\b",
        r"\bparalysis\b",
        r"\bstroke\b",
        r"పక్షవాతం|మాట\s*పడిపోయి",
    ],
    "unconscious": [
        r"\bunconscious\b",
        r"\bpassed\s+out\b",
        r"\bloss\s+of\s+consciousness\b",
        r"\bfainted\b",
        r"\bfainting\b",
        r"\bblacked\s+out\b",
        r"\bunresponsive\b",
        r"\bcollapsed\b",
        r"స్పృహ\s*(తప్ప|కోల్పో)|కళ్ళు\s*తిరుగు|కళ్లు\s*తిరుగు|మూర్ఛ",
    ],
    "severe_bleeding": [
        r"\bsevere\s+bleeding\b",
        r"\buncontrolled\s+bleeding\b",
        r"\bbleeding\s+heavily\b",
        r"\bcoughing\s+(up\s+)?blood\b",
        r"\bvomiting\s+blood\b",
        r"రక్తస్రావం|రక్తం\s*(కక్క|వస్తో|వాంత)",
    ],
    "emergency_sos": [
        r"\bsos\b",
        r"\bhelp\s+me\b",
        r"\bcall\s+(an?\s+)?ambulance\b",
        r"\bthis\s+is\s+(an?\s+)?emergency\b",
        r"\bmedical\s+emergency\b",
        r"\bemergency\b",
        r"\bi\s+need\s+(urgent\s+|immediate\s+)?help\b",
        r"\bheartache\b",
        r"\bleft\s+arm\s+pain\b",
        r"\bfell\s+down\b",
        r"\bfallen\s+down\b",
        r"\bnot\s+breathing\b",
        r"పడిపోయాను",
        r"సహాయం\s*(చేయండి|కావాలి)",
        r"కాపాడండి",
        r"అత్యవసర",
        r"ఎమర్జెన్సీ",
        r"అంబులెన్స్",
        r"ఎస్‌?ఓఎస్",
        r"बचाओ|आपातकाल|इमरजेंसी|अस्पताल",
        r"அவசரம்|காப்பாற்றுங்கள்",
        r"\bgunde.{0,12}noppi\b",
        r"\bgundello\s*noppi\b",
        r"\bgunde\s*potu\b|\bgundepotu\b",
        r"\bchathi.{0,12}noppi\b",
        r"\boopiri.{0,12}ledu\b",
        r"\bsahayam\b|\bkapadandi\b",
    ],
}

EMERGENCY_HOTLINES = {
    "National Emergency Hotline": "112",
    "Ambulance Services": "102 / 108",
    "Senior Citizen Elder Line": "14567",
    "Women / Family Helpline": "1090",
}

DISCLAIMER_TEXT = (
    "IMPORTANT NOTICE: Senior Sathi is an AI wellness assistant and does NOT automatically "
    "dispatch ambulances, alert emergency services, or place phone calls. "
    "Please call 112 immediately or reach out to a trusted family member or neighbor."
)

HARMLESS_EMERGENCY_NAV_PATTERNS = [
    r"\b(open|show|view|add|edit|list|update|delete|remove|manage|check|who\s+is|what\s+are|take\s+me\s+to|go\s+to)\s+(my\s+|the\s+)?emergency\s+contacts?\b",
    r"\bemergency\s+contacts?\s+(page|screen|list|tab|section)\b",
    r"\b(open|show|view|go\s+to|take\s+me\s+to)\s+(the\s+)?emergency\s+(page|screen|tab|section|settings)\b",
]


def screen_emergency_symptoms(text: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Deterministic regex-based screening for acute life-threatening medical emergencies.
    Bypasses LLM processing immediately if red-flag keywords are present.
    Returns: (is_emergency, category, matched_phrase)
    """
    normalized = text.lower()
    is_harmless_nav = any(re.search(p, normalized) for p in HARMLESS_EMERGENCY_NAV_PATTERNS)
    for category, patterns in RED_FLAG_PATTERNS.items():
        for pattern in patterns:
            match = re.search(pattern, normalized)
            if match:
                if is_harmless_nav and "contact" in normalized and not re.search(
                    r"\b(sos|heart|chest|ambulance|help\s+me|faint|unconscious|bleeding|breathe)\b",
                    normalized,
                ):
                    continue
                if is_harmless_nav and match.group(0).strip() == "emergency":
                    continue
                return True, category, match.group(0)
    return False, None, None


def trigger_emergency_response(
    text: str,
    category: Optional[str],
    matched_phrase: str,
    user_id: str,
    db: Session,
    background_tasks: Optional[object] = None,
    language: Optional[str] = None,
) -> Dict[str, any]:
    """
    Executes the full SOS alert workflow (in-app urgent alert, SOSEvent + Brevo emails
    to emergency contacts, and localized Telugu/English guidance).
    """
    from app.agents.aura.prompts import is_telugu_request
    use_telugu = is_telugu_request(text=text, language=language)

    # Log in-app alert notification for the elder
    try:
        from app.models.reminder import Notification
        notif = Notification(
            user_id=user_id,
            title="CRITICAL HEALTH ALERT: Emergency Assistance Advised",
            message=(
                f"You reported potential red-flag symptoms ({matched_phrase}). "
                "Please call 112 or 108 immediately. Senior Sathi does not dispatch ambulances."
            ),
            category="alert",
            priority="urgent",
        )
        db.add(notif)
        db.commit()
    except Exception as exc:
        logger.warning(f"Emergency notification write failed cleanly: {exc}")
        try:
            db.rollback()
        except Exception:
            pass

    # Automatically log SOSEvent & send Brevo email alerts to emergency contacts
    emailed_contacts = []
    sos_event_id = None
    try:
        from app.repositories.emergency_repository import emergency_contact_repository
        from app.schemas.emergency import SOSEventCreateRequest
        from app.services.emergency_service import emergency_service

        contacts = emergency_contact_repository.list_by_user(db, user_id)
        emailed_contacts = [
            {"name": c.name, "email": c.email.strip(), "phone": c.phone}
            for c in contacts
            if c.email and c.email.strip() and c.can_receive_sos
        ]
        sos_req = SOSEventCreateRequest(
            notes=f"Auto-triggered from Aura emergency detection ({matched_phrase}): {text[:240]}",
            triggered_by=f"Aura Emergency Alert ({matched_phrase})",
            status="active",
        )
        sos_res = emergency_service.trigger_sos(
            db=db,
            user_id=user_id,
            request=sos_req,
            background_tasks=background_tasks,
        )
        sos_event_id = sos_res.id
    except Exception as exc:
        logger.exception(f"Emergency SOS email dispatch failed: {exc}")
        try:
            db.rollback()
        except Exception:
            pass

    category_names = {
        "cardiac": "Acute Cardiac / Chest Concern",
        "respiratory": "Acute Respiratory Distress",
        "stroke": "Potential Stroke / Neurological Warning Signs (FAST)",
        "unconscious": "Loss of Consciousness / Syncope",
        "severe_bleeding": "Severe / Acute Bleeding",
        "emergency_sos": "Emergency SOS / Urgent Assistance Requested",
    }
    category_names_te = {
        "cardiac": "గుండె లేదా ఛాతీ అత్యవసర సమస్య",
        "respiratory": "శ్వాస తీసుకోవడంలో తీవ్ర ఇబ్బంది",
        "stroke": "పక్షవాతం / మెదడు సంబంధిత అత్యవసర సంకేతాలు",
        "unconscious": "స్పృహ కోల్పోవడం / పడిపోవడం",
        "severe_bleeding": "తీవ్ర రక్తస్రావం",
        "emergency_sos": "అత్యవసర SOS సహాయం",
    }
    cat_label = category_names.get(category, "Acute Medical Emergency")
    cat_label_te = category_names_te.get(category, "అత్యవసర వైద్య పరిస్థితి")

    hotlines_str = "\n".join([f"- **{name}**: `{number}`" for name, number in EMERGENCY_HOTLINES.items()])

    if use_telugu:
        if emailed_contacts:
            contact_lines = "\n".join(
                [f"- **{c['name']}** (`{c['email']}`) • ఫోన్: `{c['phone']}`" for c in emailed_contacts]
            )
            contacts_section = (
                f"**మీ అత్యవసర కుటుంబ సభ్యులకు ఇమెయిల్ పంపబడింది:**\n"
                f"{contact_lines}\n\n"
            )
        else:
            contacts_section = (
                "**అత్యవసర కాంటాక్ట్ గమనిక:** SOS ఇమెయిల్‌ల కోసం ఇమెయిల్ ఉన్న కాంటాక్ట్ నమోదు కాలేదు. "
                "దయచేసి వెంటనే మీ కుటుంబ సభ్యులకు లేదా `112` కు ఫోన్ చేయండి.\n\n"
            )

        hotlines_te = (
            "- **జాతీయ అత్యవసర సహాయం (National Emergency Hotline)**: `112`\n"
            "- **అంబులెన్స్ సేవలు (Ambulance Services)**: `102 / 108`\n"
            "- **సీనియర్ సిటిజన్ ఎల్డర్ లైన్**: `14567`\n"
            "- **మహిళా / కుటుంబ సహాయవాణి**: `1090`"
        )
        response_content = (
            f"⚠️ **అత్యవసర ఆరోగ్య హెచ్చరిక: {cat_label_te}**\n\n"
            f"మీరు **'{matched_phrase}'** అని తెలిపారు — దీనికి తక్షణ వైద్య సహాయం అవసరం కావచ్చు.\n\n"
            f"{contacts_section}"
            f"**దయచేసి వెంటనే అత్యవసర సేవలకు కాల్ చేయండి:**\n"
            f"{hotlines_te}\n\n"
            f"🛡️ *గమనిక: Senior Sathi ఒక AI సహాయకుడు మాత్రమే; ఇది స్వయంచాలకంగా అంబులెన్స్ పంపదు లేదా ఫోన్ కాల్స్ చేయదు "
            f"(does NOT automatically dispatch ambulances). దయచేసి వెంటనే `112` కు కాల్ చేయండి.*"
        )
    else:
        if emailed_contacts:
            contact_lines = "\n".join(
                [f"- **{c['name']}** (`{c['email']}`) • Phone: `{c['phone']}`" for c in emailed_contacts]
            )
            contacts_section = (
                f"**Emergency Email Alerts Sent Automatically:**\n"
                f"{contact_lines}\n\n"
            )
        else:
            contacts_section = (
                "**Emergency Contacts Alert:** No emergency contact with an active email address is registered on file. "
                "Please call your primary caregiver or family member directly right away.\n\n"
            )

        response_content = (
            f"⚠️ **URGENT HEALTH ALERT: {cat_label}**\n\n"
            f"You mentioned **'{matched_phrase}'**, which may indicate an acute medical condition requiring immediate emergency care.\n\n"
            f"{contacts_section}"
            f"**Please contact emergency services immediately:**\n"
            f"{hotlines_str}\n\n"
            f"🛡️ *{DISCLAIMER_TEXT}*"
        )

    return {
        "is_emergency": True,
        "category": category,
        "matched_phrase": matched_phrase,
        "content": response_content,
        "hotlines": EMERGENCY_HOTLINES,
        "disclaimer": DISCLAIMER_TEXT,
        "sos_event_id": sos_event_id,
        "emailed_contacts": emailed_contacts,
    }


def handle_emergency_screening(
    text: str,
    user_id: str,
    db: Session,
    background_tasks: Optional[object] = None,
    language: Optional[str] = None,
) -> Optional[Dict[str, any]]:
    """
    Evaluates text for emergency warnings. If found, dispatches SOS emails & alert response.
    """
    is_emergency, category, matched_phrase = screen_emergency_symptoms(text)
    if not is_emergency:
        return None
    return trigger_emergency_response(
        text=text,
        category=category,
        matched_phrase=matched_phrase or "emergency",
        user_id=user_id,
        db=db,
        background_tasks=background_tasks,
        language=language,
    )

