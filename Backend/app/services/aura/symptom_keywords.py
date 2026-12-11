import re
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class HealthSymptom:
    label: str
    systemic: bool = False
    pain_related: bool = False


_SYMPTOM_TERMS = [
    ("common cold", HealthSymptom("Common cold (జలుబు)", systemic=True)),
    ("jalubu", HealthSymptom("Common cold (జలుబు)", systemic=True)),
    ("jalsubu", HealthSymptom("Common cold (జలుబు)", systemic=True)),
    ("jslubu", HealthSymptom("Common cold (జలుబు)", systemic=True)),
    ("జలుబు", HealthSymptom("Common cold (జలుబు)", systemic=True)),
    ("cold", HealthSymptom("Common cold (జలుబు)", systemic=True)),
    ("weakness", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("nirasam", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("neerasam", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("నీరసం", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("fatigue", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("tiredness", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("alasata", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("అలసట", HealthSymptom("Weakness / fatigue (నీరసం)", systemic=True)),
    ("fever", HealthSymptom("Fever (జ్వరం)", systemic=True)),
    ("feverish", HealthSymptom("Fever (జ్వరం)", systemic=True)),
    ("jwaram", HealthSymptom("Fever (జ్వరం)", systemic=True)),
    ("జ్వరం", HealthSymptom("Fever (జ్వరం)", systemic=True)),
    ("cough", HealthSymptom("Cough (దగ్గు)", systemic=True)),
    ("daggu", HealthSymptom("Cough (దగ్గు)", systemic=True)),
    ("దగ్గు", HealthSymptom("Cough (దగ్గు)", systemic=True)),
    ("sneezing", HealthSymptom("Sneezing (తుమ్ములు)", systemic=True)),
    ("thummulu", HealthSymptom("Sneezing (తుమ్ములు)", systemic=True)),
    ("tummulu", HealthSymptom("Sneezing (తుమ్ములు)", systemic=True)),
    ("తుమ్ములు", HealthSymptom("Sneezing (తుమ్ములు)", systemic=True)),
    ("nausea", HealthSymptom("Nausea (వికారం)", systemic=True)),
    ("vikaram", HealthSymptom("Nausea (వికారం)", systemic=True)),
    ("వికారం", HealthSymptom("Nausea (వికారం)", systemic=True)),
    ("vomiting", HealthSymptom("Vomiting (వాంతులు)", systemic=True)),
    ("vaantulu", HealthSymptom("Vomiting (వాంతులు)", systemic=True)),
    ("vantulu", HealthSymptom("Vomiting (వాంతులు)", systemic=True)),
    ("వాంతులు", HealthSymptom("Vomiting (వాంతులు)", systemic=True)),
    ("dizziness", HealthSymptom("Dizziness (తల తిరగడం)", systemic=True)),
    ("తల తిరగడం", HealthSymptom("Dizziness (తల తిరగడం)", systemic=True)),
    ("sore throat", HealthSymptom("Sore throat (గొంతు నొప్పి)", systemic=True)),
    ("గొంతు నొప్పి", HealthSymptom("Sore throat (గొంతు నొప్పి)", systemic=True)),
    ("diarrhea", HealthSymptom("Diarrhea (విరేచనాలు)", systemic=True)),
    ("విరేచనాలు", HealthSymptom("Diarrhea (విరేచనాలు)", systemic=True)),
    ("headache", HealthSymptom("Headache (తలనొప్పి)", pain_related=True)),
    ("talanoppi", HealthSymptom("Headache (తలనొప్పి)", pain_related=True)),
    ("తలనొప్పి", HealthSymptom("Headache (తలనొప్పి)", pain_related=True)),
    ("pain", HealthSymptom("Pain / discomfort", pain_related=True)),
    ("ache", HealthSymptom("Pain / discomfort", pain_related=True)),
    ("hurt", HealthSymptom("Pain / discomfort", pain_related=True)),
    ("hurts", HealthSymptom("Pain / discomfort", pain_related=True)),
    ("నొప్పి", HealthSymptom("Pain / discomfort", pain_related=True)),
]

_REPORT_CONTEXT_PATTERNS = (
    re.compile(r"\b(?:i have|i've got|i got|i feel|i'm feeling|im feeling|i am feeling|i am having|i'm having|my)\b"),
    re.compile(r"\b(?:naku|naaku)\b"),
)
_STATE_MARKERS = (
    "undhi",
    "vundhi",
    "undi",
    "vundi",
    "ga undi",
    "ga vundhi",
    "ఉంది",
    "వుంది",
    "ఉన్నాను",
    "వస్తోంది",
    "గా ఉంది",
)
_QUESTION_MARKERS = (
    "what is",
    "what causes",
    "why",
    "how",
    "meaning",
    "treatment",
    "ఏమిటి",
    "ఏమిటో",
    "ఎందుకు",
    "ఎలా",
    "అంటే",
)


def _contains_term(text: str, term: str) -> bool:
    if term.isascii():
        return bool(re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", text))
    return term in text


def _find_terms(text: str) -> List[HealthSymptom]:
    normalized = text.casefold()
    matches: List[HealthSymptom] = []
    seen = set()
    for term, symptom in _SYMPTOM_TERMS:
        if symptom.label not in seen and _contains_term(normalized, term):
            matches.append(symptom)
            seen.add(symptom.label)
    return matches


def has_health_symptom_keyword(text: str) -> bool:
    return bool(_find_terms(text.casefold()))


def find_reported_health_symptoms(text: str) -> List[HealthSymptom]:
    normalized = text.casefold().strip()
    matches = _find_terms(normalized)
    if not matches:
        return []

    has_context = any(pattern.search(normalized) for pattern in _REPORT_CONTEXT_PATTERNS)
    has_state = any(marker in normalized for marker in _STATE_MARKERS)
    if has_context or has_state:
        return matches

    if "?" in normalized or any(marker in normalized for marker in _QUESTION_MARKERS):
        return []
    if len(normalized.split()) <= 2:
        return matches
    return []


def is_systemic_health_report(text: str) -> bool:
    matches = find_reported_health_symptoms(text)
    return bool(matches) and all(symptom.systemic for symptom in matches)
