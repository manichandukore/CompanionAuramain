"""
Aura Entity Extractor.
Extracts clinical parameters and verifies completeness before action proposal.
"""
import re
from typing import Any, Dict, List, Optional, Tuple


class EntityExtractor:
    """
    Extracts structured entities from elder conversational input and detects missing required details.
    """

    @staticmethod
    def extract_medication(text: str, context: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, Any], List[str], Optional[str]]:
        """
        Extracts medication details.
        Returns: (extracted_dict, missing_fields, follow_up_prompt)
        """
        s = text.lower()
        extracted: Dict[str, Any] = dict(context or {})

        # 1. Medicine Name
        if "name" not in extracted:
            # Check common patterns: 'add dolo 650', 'tablet telmisartan', 'metformin 500mg'
            m = re.search(r"\b(?:add|tablet|medicine|pill)\s+([a-zA-Z0-9\s\-]+?)(?:\s+(?:for|daily|once|twice|after|before|every)|\.|$)", text, re.IGNORECASE)
            if m:
                extracted["name"] = m.group(1).strip()
            elif "dolo 650" in s or "dolo" in s:
                extracted["name"] = "Dolo 650"
            elif "metformin" in s:
                extracted["name"] = "Metformin"
            elif "telmisartan" in s:
                extracted["name"] = "Telmisartan"

        # 2. Dosage
        if "dosage" not in extracted:
            m_dose = re.search(r"(\d+\s*(?:mg|mcg|ml|g|tablet|tablets|capsule|capsules))", text, re.IGNORECASE)
            if m_dose:
                extracted["dosage"] = m_dose.group(1)
            elif extracted.get("name") and "650" in extracted["name"]:
                extracted["dosage"] = "650mg"

        # 3. Frequency
        if "frequency" not in extracted:
            if "twice" in s or "two times" in s or "2 times" in s:
                extracted["frequency"] = "twice_daily"
                extracted.setdefault("scheduled_times", ["09:00", "21:00"])
            elif "thrice" in s or "three times" in s or "3 times" in s:
                extracted["frequency"] = "thrice_daily"
                extracted.setdefault("scheduled_times", ["08:00", "14:00", "20:00"])
            elif "once" in s or "1 time" in s or "daily" in s:
                extracted["frequency"] = "once_daily"
                extracted.setdefault("scheduled_times", ["09:00"])
            elif "as needed" in s or "sos" in s:
                extracted["frequency"] = "as_needed"
                extracted.setdefault("scheduled_times", ["09:00"])

        # 4. Instructions
        if "instructions" not in extracted:
            if "before meal" in s or "before food" in s or "empty stomach" in s:
                extracted["instructions"] = "before_meal"
            elif "after meal" in s or "after lunch" in s or "after dinner" in s or "after food" in s:
                extracted["instructions"] = "after_meal"
            elif "with meal" in s or "with food" in s or "with lunch" in s:
                extracted["instructions"] = "with_meal"

        # Check required fields: name, dosage, frequency, instructions
        required = ["name", "dosage", "frequency", "instructions"]
        missing = [f for f in required if f not in extracted or not extracted[f]]

        if missing:
            med_name = extracted.get("name", "the medication")
            if "dosage" in missing and "instructions" in missing:
                prompt = f"Please provide the prescribed dosage for {med_name} (e.g. 650mg or 1 tablet) and whether it should be taken before, with, or after meals."
            elif "dosage" in missing:
                prompt = f"What dosage was prescribed for {med_name} (e.g. 500mg, 650mg)?"
            elif "instructions" in missing:
                prompt = f"Should {med_name} be taken before, with, or after meals?"
            elif "frequency" in missing:
                prompt = f"How frequently should {med_name} be taken (e.g. once daily, twice daily)?"
            else:
                prompt = f"Please specify the missing prescription details ({', '.join(missing)}) for {med_name}."
            return extracted, missing, prompt

        # Default optional fields
        extracted.setdefault("scheduled_times", ["09:00"])
        extracted.setdefault("purpose", "Prescribed treatment")
        extracted.setdefault("current_stock", 30)
        extracted.setdefault("refill_threshold", 7)
        extracted.setdefault("prescribed_by", "Dr. Example")

        return extracted, [], None

    @staticmethod
    def extract_symptom(text: str, context: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, Any], List[str], Optional[str]]:
        s = text.lower()
        extracted: Dict[str, Any] = dict(context or {})

        # Body region identification
        if "body_region_id" not in extracted:
            if "left knee" in s:
                extracted["body_region_id"] = "knee_left"
                extracted.setdefault("symptom_name", "Left Knee Discomfort")
            elif "right knee" in s or "knees" in s or "knee" in s:
                extracted["body_region_id"] = "knee_right"
                extracted.setdefault("symptom_name", "Right Knee Ache")
            elif "lower back" in s or "back ache" in s or "back pain" in s:
                extracted["body_region_id"] = "lower_back"
                extracted.setdefault("symptom_name", "Lower Back Pain")
            elif "head" in s or "headache" in s:
                extracted["body_region_id"] = "head"
                extracted.setdefault("symptom_name", "Headache")
            elif "left shoulder" in s:
                extracted["body_region_id"] = "shoulder_left"
                extracted.setdefault("symptom_name", "Left Shoulder Pain")
            elif "right shoulder" in s or "shoulder" in s:
                extracted["body_region_id"] = "shoulder_right"
                extracted.setdefault("symptom_name", "Right Shoulder Pain")
            elif "neck" in s:
                extracted["body_region_id"] = "neck"
                extracted.setdefault("symptom_name", "Neck Stiffness")
            elif "chest" in s:
                extracted["body_region_id"] = "chest"
                extracted.setdefault("symptom_name", "Chest Discomfort")
            else:
                extracted["body_region_id"] = "knee_right"
                extracted.setdefault("symptom_name", "Discomfort")

        # Pain type
        if "pain_type" not in extracted:
            for pt in ["sharp", "throbbing", "aching", "dull", "burning", "stiffness"]:
                if pt in s:
                    extracted["pain_type"] = pt
                    break
            if "pain_type" not in extracted:
                extracted["pain_type"] = "aching"

        # Severity (0-10)
        if "severity" not in extracted:
            m_sev = re.search(r"\b(\d{1,2})\s*(?:out of 10|\/10)?\b", text)
            if m_sev and 0 <= int(m_sev.group(1)) <= 10:
                extracted["severity"] = int(m_sev.group(1))
            elif "severe" in s or "terrible" in s or "unbearable" in s:
                extracted["severity"] = 8
            elif "mild" in s or "slight" in s or "little" in s:
                extracted["severity"] = 3
            else:
                extracted["severity"] = 5

        # Onset / Duration
        if "onset_duration" not in extracted:
            m_dur = re.search(r"(?:since|for)\s+([a-zA-Z0-9\s]+?)(?:\.|$)", text)
            if m_dur:
                extracted["onset_duration"] = m_dur.group(1).strip()
            else:
                extracted["onset_duration"] = "Recent onset"

        extracted.setdefault("notes", "Reported via Aura AI Assistant")
        return extracted, [], None

    @staticmethod
    def extract_appointment(text: str, context: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, Any], List[str], Optional[str]]:
        s = text.lower()
        extracted: Dict[str, Any] = dict(context or {})

        if "doctor_name" not in extracted:
            m_doc = re.search(r"(?:dr\.?|doctor)\s+([a-zA-Z\s]+?)(?:\s+at|\s+on|\s+for|\.|$)", text, re.IGNORECASE)
            if m_doc:
                extracted["doctor_name"] = f"Dr. {m_doc.group(1).strip()}"
            else:
                extracted["doctor_name"] = "Dr. Example"

        extracted.setdefault("specialty", "Cardiology" if "heart" in s else "General Physician")
        extracted.setdefault("clinic_hospital", "Example Clinic")
        extracted.setdefault("type", "in_person")
        extracted.setdefault("purpose", "Routine Health Checkup")
        extracted.setdefault("date_time", "2026-11-20T10:30:00Z")

        return extracted, [], None


entity_extractor = EntityExtractor()

