from typing import Any, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from app.services.aura.screening import (
    handle_emergency_screening,
    screen_emergency_symptoms,
    DISCLAIMER_TEXT,
    EMERGENCY_HOTLINES,
)
from app.services.aura.sanitizer import (
    check_and_sanitize_prompt,
    SAFE_INJECTION_REFUSAL,
    PROMPT_INJECTION_PATTERNS,
)


class SafetyGuard:
    """
    Deterministic safety and security guardrail for Aura AI.
    Runs ahead of LLM calls to detect emergencies and adversarial prompts.
    """

    @staticmethod
    def screen_emergency(
        content: str,
        user_id: str,
        db: Session,
        background_tasks: Optional[Any] = None,
        language: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        return handle_emergency_screening(
            text=content,
            user_id=user_id,
            db=db,
            background_tasks=background_tasks,
            language=language,
        )

    @staticmethod
    def check_prompt_injection(content: str) -> Tuple[bool, str]:
        is_injection, sanitized = check_and_sanitize_prompt(content)
        if is_injection:
            return True, SAFE_INJECTION_REFUSAL
        return False, sanitized


safety_guard = SafetyGuard()

