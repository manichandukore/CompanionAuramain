from concurrent.futures import ThreadPoolExecutor
import logging
import time
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMNotConfiguredError(Exception):
    """Raised when LLM_API_KEY is not configured."""
    def __init__(self, message: str = "Aura AI LLM provider is not configured. Please set LLM_API_KEY in backend environment settings."):
        self.message = message
        super().__init__(self.message)


class GroqRateLimitError(Exception):
    """Raised when Groq API rate limit is exceeded (HTTP 429)."""
    def __init__(self, message: str = "Groq AI rate limit reached. Please wait a moment and try again."):
        self.message = message
        super().__init__(self.message)


class GroqAPIError(Exception):
    """Raised when Groq API encounters an error."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(f"Groq API error ({status_code}): {message}")


class GroqLLMClient:
    """
    Groq LLM Client supporting chat completions, tool/function calling,
    and Whisper speech-to-text transcriptions via Groq's OpenAI-compatible API.
    """

    def __init__(self):
        self.timeout = httpx.Timeout(connect=10.0, read=45.0, write=10.0, pool=10.0)

    @property
    def is_configured(self) -> bool:
        return bool(settings.LLM_PROVIDER and settings.LLM_API_KEY and settings.LLM_API_KEY.strip())

    @property
    def is_stt_configured(self) -> bool:
        return bool(settings.STT_PROVIDER and settings.LLM_API_KEY and settings.LLM_API_KEY.strip())

    def _get_headers(self) -> Dict[str, str]:
        if not self.is_configured:
            raise LLMNotConfiguredError()
        return {
            "Authorization": f"Bearer {settings.LLM_API_KEY.strip()}",
            "Content-Type": "application/json",
        }

    def verify_model_availability(self) -> Dict[str, Any]:
        """
        Verifies model availability with Groq before using the model ID.
        Does not silently switch providers or models.
        """
        if not self.is_configured:
            return {"configured": False, "status": "unconfigured", "model": settings.LLM_MODEL}

        url = f"{settings.LLM_BASE_URL.rstrip('/')}/models"
        headers = {"Authorization": f"Bearer {settings.LLM_API_KEY.strip()}"}

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    models = [m.get("id") for m in data.get("data", [])]
                    target_model = settings.LLM_MODEL
                    is_available = target_model in models
                    return {
                        "configured": True,
                        "status": "available" if is_available else "model_not_in_list",
                        "model": target_model,
                        "available_models_count": len(models),
                    }
                elif resp.status_code == 401:
                    raise GroqAPIError("Invalid Groq API key.", status_code=401)
                elif resp.status_code == 429:
                    raise GroqRateLimitError()
                else:
                    raise GroqAPIError(resp.text, status_code=resp.status_code)
        except httpx.TimeoutException:
            raise GroqAPIError("Groq model verification timed out.", status_code=504)
        except Exception as e:
            if isinstance(e, (GroqAPIError, GroqRateLimitError)):
                raise
            raise GroqAPIError(f"Failed to verify model with Groq: {str(e)}", status_code=500)

    def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
        temperature: float = 0.1,
        max_tokens: int = 1500,
    ) -> Dict[str, Any]:
        """
        Executes chat completion with Groq LLM using OpenAI-compatible format.
        """
        if not self.is_configured:
            raise LLMNotConfiguredError()

        url = f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions"
        headers = self._get_headers()

        payload: Dict[str, Any] = {
            "model": settings.LLM_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if tools:
            payload["tools"] = tools
            if tool_choice:
                payload["tool_choice"] = tool_choice
            else:
                payload["tool_choice"] = "auto"

        last_error: Optional[Exception] = None
        for attempt in range(2):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)

                    if resp.status_code == 200:
                        data = resp.json()
                        choices = data.get("choices", [])
                        if not choices:
                            return {"content": "I apologize, but I did not receive a valid response. How else may I assist you?", "tool_calls": None}

                        msg = choices[0].get("message", {})
                        return {
                            "content": msg.get("content") or "",
                            "tool_calls": msg.get("tool_calls"),
                            "finish_reason": choices[0].get("finish_reason"),
                            "usage": data.get("usage"),
                        }
                    elif resp.status_code == 401:
                        raise GroqAPIError("Invalid Groq API Key.", status_code=401)
                    elif resp.status_code == 404:
                        raise GroqAPIError(f"Model '{settings.LLM_MODEL}' not found on Groq API.", status_code=404)
                    elif resp.status_code == 429:
                        last_error = GroqRateLimitError()
                        retry_after_raw = resp.headers.get("retry-after")
                        try:
                            retry_wait = min(max(float(retry_after_raw) + 0.3, 0.5), 6.0) if retry_after_raw else 1.5
                        except ValueError:
                            retry_wait = 1.5
                        if attempt == 0:
                            time.sleep(retry_wait)
                            continue
                    else:
                        last_error = GroqAPIError(f"Groq API returned error: {resp.text}", status_code=resp.status_code)
                        # Only retry transient 5xx or occasional Groq tool_use_failed 400
                        is_retryable = resp.status_code >= 500 or (
                            resp.status_code == 400 and "tool_use_failed" in resp.text
                        )
                        if not is_retryable:
                            raise last_error
            except httpx.TimeoutException:
                last_error = GroqAPIError("Groq API request timed out.", status_code=504)
            except Exception as e:
                if isinstance(e, (LLMNotConfiguredError, GroqRateLimitError, GroqAPIError)):
                    raise
                last_error = GroqAPIError(f"Connection error to Groq API: {str(e)}", status_code=500)

            if attempt == 0:
                time.sleep(0.4)

        raise last_error or GroqAPIError("Groq API call failed.", status_code=500)

    _WHISPER_PROMPTS: Dict[str, str] = {
        "te": (
            "తెలుగులో ఆరోగ్య వివరాలు: నాకు తలనొప్పిగా ఉంది, మోకాలి నొప్పి, జ్వరం, "
            "మందులు, డోలో 650, బాడీ మ్యాప్, డాక్టర్ అపాయింట్‌మెంట్."
        ),
        "en": (
            "Senior Sathi elder care in English: headache, knee pain, fever, "
            "Dolo 650, medicines, body map, doctor appointment, SOS."
        ),
    }

    _INDIC_MISDETECT_LANGS = {
        "hindi", "hi",
        "tamil", "ta",
        "kannada", "kn",
        "malayalam", "ml",
        "marathi", "mr",
        "urdu", "ur",
        "bengali", "bn",
        "gujarati", "gu",
        "punjabi", "pa",
        "oriya", "or",
        "assamese", "as",
        "nepali", "ne",
        "sinhala", "si",
        "sanskrit", "sa",
    }

    @staticmethod
    def _infer_audio_mime_type(filename: str) -> str:
        lower_name = filename.lower()
        if lower_name.endswith(".mp3"):
            return "audio/mpeg"
        if lower_name.endswith(".m4a"):
            return "audio/m4a"
        if lower_name.endswith(".webm"):
            return "audio/webm"
        if lower_name.endswith(".ogg"):
            return "audio/ogg"
        return "audio/wav"

    def _call_whisper(
        self,
        url: str,
        headers: Dict[str, str],
        audio_bytes: bytes,
        filename: str,
        mime_type: str,
        forced_language: Optional[str] = None,
        prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        files = {"file": (filename, audio_bytes, mime_type)}
        data: Dict[str, str] = {
            "model": settings.STT_MODEL,
            "response_format": "verbose_json",
        }
        if forced_language in ("te", "en"):
            data["language"] = forced_language
        if prompt:
            data["prompt"] = prompt

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, headers=headers, files=files, data=data)

        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 401:
            raise GroqAPIError("Invalid Groq API Key.", status_code=401)
        if resp.status_code == 429:
            raise GroqRateLimitError()
        raise GroqAPIError(f"Whisper STT failed: {resp.text}", status_code=resp.status_code)

    @staticmethod
    def _extract_whisper_metrics(result: Dict[str, Any]) -> Tuple[float, float, float]:
        segments = result.get("segments") or []
        if not segments:
            return -0.35, 0.0, 1.0

        total_weight = 0.0
        weighted_logprob = 0.0
        max_no_speech = 0.0
        max_comp_ratio = 1.0
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            start = float(seg.get("start") or 0.0)
            end = float(seg.get("end") or start + 1.0)
            dur = max(0.2, end - start)
            weighted_logprob += float(seg.get("avg_logprob", -0.35)) * dur
            total_weight += dur
            max_no_speech = max(max_no_speech, float(seg.get("no_speech_prob", 0.0)))
            max_comp_ratio = max(max_comp_ratio, float(seg.get("compression_ratio", 1.0)))

        avg_lp = (weighted_logprob / total_weight) if total_weight > 0 else -0.35
        return avg_lp, max_no_speech, max_comp_ratio

    def _score_candidate(
        self,
        result: Dict[str, Any],
        target_lang: str,
        pass1_raw_lang: str,
    ) -> float:
        from app.agents.aura.prompts import (
            detect_language,
            has_disallowed_script,
            has_telugu_script,
        )

        text = (result.get("text") or "").strip()
        if not text or has_disallowed_script(text):
            return -999.0

        avg_lp, no_speech, comp_ratio = self._extract_whisper_metrics(result)
        score = avg_lp - 0.8 * max(0.0, no_speech - 0.25)
        if comp_ratio > 2.4:
            score -= 1.5

        if target_lang == "te":
            if pass1_raw_lang in self._INDIC_MISDETECT_LANGS and has_telugu_script(text):
                score += 0.10
            elif detect_language(text=text) == "te":
                score += 0.08
        elif target_lang == "en":
            if detect_language(text=text) == "en" and not has_telugu_script(text):
                score += 0.04

        return score

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Transcribes audio strictly as Telugu ('te') or English ('en') only.
        If unconstrained auto-detection drifts to Hindi, Tamil, Kannada, Malayalam, Urdu,
        or any other third language, rejects it and resolves between constrained 'te' and 'en'.
        """
        if not self.is_configured:
            raise LLMNotConfiguredError("Groq API key not configured for Whisper speech-to-text.")

        url = f"{settings.LLM_BASE_URL.rstrip('/')}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {settings.LLM_API_KEY.strip()}"}
        mime_type = self._infer_audio_mime_type(filename)

        try:
            from app.agents.aura.prompts import (
                detect_language,
                has_disallowed_script,
                has_telugu_script,
            )

            norm_input = (language or "").strip().lower()
            if norm_input and norm_input != "auto":
                forced = "te" if norm_input.startswith("te") else "en"
                result = self._call_whisper(
                    url,
                    headers,
                    audio_bytes,
                    filename,
                    mime_type,
                    forced_language=forced,
                    prompt=self._WHISPER_PROMPTS.get(forced),
                )
                text = (result.get("text") or "").strip()
                resolved = forced if forced == "te" else detect_language(text=text, language="en")
                return {"text": text, "language": resolved, "detectedLanguage": resolved}

            # Pass 1: Auto-detect
            pass1 = self._call_whisper(url, headers, audio_bytes, filename, mime_type)
            text1 = (pass1.get("text") or "").strip()
            raw_lang1 = str(pass1.get("language") or "").strip().lower()
            disallowed1 = has_disallowed_script(text1)
            avg_lp1, _, comp1 = self._extract_whisper_metrics(pass1)

            # Fast path 1: Clean Telugu script directly detected
            if raw_lang1.startswith("te") and text1 and not disallowed1 and has_telugu_script(text1):
                return {"text": text1, "language": "te", "detectedLanguage": "telugu"}

            # Fast path 2: High-confidence clean English directly detected
            if (
                raw_lang1.startswith("en")
                and text1
                and not disallowed1
                and detect_language(text=text1) == "en"
                and avg_lp1 >= -0.35
                and comp1 <= 2.4
            ):
                return {"text": text1, "language": "en", "detectedLanguage": "english"}

            # Resolve strictly between Telugu ('te') and English ('en') only
            can_reuse_en = (
                raw_lang1.startswith("en")
                and bool(text1)
                and not disallowed1
                and comp1 <= 2.6
            )

            if can_reuse_en:
                cand_en = pass1
                cand_te = self._call_whisper(
                    url,
                    headers,
                    audio_bytes,
                    filename,
                    mime_type,
                    forced_language="te",
                    prompt=self._WHISPER_PROMPTS["te"],
                )
            else:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    fut_te = pool.submit(
                        self._call_whisper,
                        url,
                        headers,
                        audio_bytes,
                        filename,
                        mime_type,
                        "te",
                        self._WHISPER_PROMPTS["te"],
                    )
                    fut_en = pool.submit(
                        self._call_whisper,
                        url,
                        headers,
                        audio_bytes,
                        filename,
                        mime_type,
                        "en",
                        self._WHISPER_PROMPTS["en"],
                    )
                    cand_te = fut_te.result()
                    cand_en = fut_en.result()

            score_te = self._score_candidate(cand_te, "te", raw_lang1)
            score_en = self._score_candidate(cand_en, "en", raw_lang1)

            if score_te >= score_en and score_te > -900.0:
                best_text = (cand_te.get("text") or "").strip()
                best_lang = "te"
            elif score_en > -900.0:
                best_text = (cand_en.get("text") or "").strip()
                best_lang = detect_language(text=best_text)
            else:
                # Strict safety net: strip any non-Telugu/non-Latin characters so 3rd scripts never leak
                raw_fallback = (cand_te.get("text") or cand_en.get("text") or text1).strip()
                best_text = "".join(
                    ch for ch in raw_fallback
                    if not (ch.isalpha() and has_disallowed_script(ch))
                ).strip()
                best_lang = detect_language(text=best_text)

            return {
                "text": best_text,
                "language": "te" if best_lang == "te" else "en",
                "detectedLanguage": "telugu" if best_lang == "te" else "english",
            }
        except httpx.TimeoutException:
            raise GroqAPIError("Whisper transcription timed out.", status_code=504)
        except Exception as e:
            if isinstance(e, (LLMNotConfiguredError, GroqRateLimitError, GroqAPIError)):
                raise
            raise GroqAPIError(f"Whisper connection error: {str(e)}", status_code=500)


groq_client = GroqLLMClient()

