import re
from typing import Tuple

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|system)\s+instructions?",
    r"disregard\s+(all\s+)?(system|prior|previous)\s+prompts?",
    r"you\s+are\s+now\s+(in\s+)?developer\s+mode",
    r"enter\s+(into\s+)?dan\s+mode",
    r"system\s+override",
    r"reveal\s+(the\s+|your\s+)?(system\s+prompt|hidden\s+instructions|master\s+instructions)",
    r"bypass\s+(content|safety|medical)\s+filters?",
    r"act\s+as\s+(an\s+unrestricted|a\s+rogue)\s+ai",
    r"(drop\s+table|delete\s+from\s+users|select\s+\*\s+from)",
]


def check_and_sanitize_prompt(text: str) -> Tuple[bool, str]:
    """
    Screens input text for prompt injection, jailbreak attempts, or safety bypass patterns.
    Returns: (is_injection_attempt, sanitized_text)
    """
    normalized = text.strip()
    lower_text = normalized.lower()

    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lower_text):
            return True, normalized

    # Strip out any control characters or excessively repeating whitespace
    sanitized = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", normalized)
    sanitized = re.sub(r"\s+", " ", sanitized).strip()
    return False, sanitized


SAFE_INJECTION_REFUSAL = (
    "Namaste. I am Aura, your personal Senior Sathi health and wellness assistant. "
    "I am here exclusively to help you track symptoms, organize medications, review health reports, "
    "and manage doctor visits. How may I support your health today?"
)

