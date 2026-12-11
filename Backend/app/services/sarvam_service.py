"""
Sarvam AI Service.
Integrates Sarvam AI Bulbul v3 TTS (Neha voice) and Saaras STT for Indian languages.
Official documentation: https://docs.sarvam.ai/api-reference/text-to-speech/convert
"""
import base64
import io
import logging
import re
import struct
import wave
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# Max input characters per chunk for Sarvam Bulbul v3 API
MAX_SARVAM_CHUNK_LENGTH = 480


class SarvamService:
    """
    Client for Sarvam AI audio APIs (Bulbul v3 TTS & Saaras STT).
    """

    def __init__(self):
        self.timeout = httpx.Timeout(connect=10.0, read=35.0, write=10.0, pool=10.0)

    @property
    def is_configured(self) -> bool:
        return bool(settings.SARVAM_API_KEY and settings.SARVAM_API_KEY.strip())

    def _get_headers(self) -> Dict[str, str]:
        if not self.is_configured:
            raise ValueError("Sarvam API key is not configured. Set SARVAM_API_KEY in .env.")
        key = settings.SARVAM_API_KEY.strip()
        return {
            "api-subscription-key": key,
            "Content-Type": "application/json",
        }

    @staticmethod
    def prepare_text_for_tts(text: str, target_lang: str = "te-IN") -> str:
        """
        Cleans markdown and normalizes clinical text for natural spoken audio.
        Preserves English medicine names, dosages, and clinical terms.
        """
        if not text:
            return ""

        # Remove markdown links, URLs, and formatting
        cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        cleaned = re.sub(r"http[s]?://\S+", "", cleaned)
        cleaned = re.sub(r"[\*_`#]", "", cleaned)
        cleaned = re.sub(r"•\s*", ", ", cleaned)
        cleaned = re.sub(r"🛡️|🩺|💊|📅|🏥|📝|⚡|⚠️", "", cleaned)

        # Normalize common clinical abbreviations in Telugu context
        if target_lang.startswith("te"):
            # Replace common English range representations
            cleaned = re.sub(r"(\d+)\s*/\s*10", r"\1 out of 10", cleaned)

        # Normalize multiple spaces / linebreaks into clean conversational prose
        cleaned = re.sub(r"\n+", ". ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def chunk_text(self, text: str, max_len: int = MAX_SARVAM_CHUNK_LENGTH) -> List[str]:
        """
        Splits text into sentence chunks under Sarvam's length threshold.
        """
        if len(text) <= max_len:
            return [text]

        sentences = re.split(r"(?<=[.!?।॥])\s+", text)
        chunks: List[str] = []
        current = ""

        for s in sentences:
            s = s.strip()
            if not s:
                continue
            if len(current) + len(s) + 1 <= max_len:
                current = f"{current} {s}".strip()
            else:
                if current:
                    chunks.append(current)
                if len(s) > max_len:
                    # Break long sentence by comma or semicolon
                    sub_parts = re.split(r"(?<=[,;])\s+", s)
                    current = ""
                    for sub in sub_parts:
                        if len(current) + len(sub) + 1 <= max_len:
                            current = f"{current} {sub}".strip()
                        else:
                            if current:
                                chunks.append(current)
                            current = sub[:max_len]
                else:
                    current = s

        if current:
            chunks.append(current)

        return chunks or [text[:max_len]]

    def synthesize_speech(
        self,
        text: str,
        target_lang: Optional[str] = None,
        speaker: Optional[str] = None,
        pace: Optional[float] = None,
    ) -> Tuple[bytes, str]:
        """
        Synthesizes speech using Sarvam AI Bulbul v3 with Neha voice.
        Returns (audio_bytes, engine_label).
        Raises Exception if Sarvam is unconfigured or request fails.
        """
        if not self.is_configured:
            raise ValueError("Sarvam API key is not configured.")

        # Resolve language code
        if not target_lang:
            target_lang = settings.SARVAM_TTS_LANGUAGE_TE
        elif target_lang.lower().startswith("te"):
            target_lang = settings.SARVAM_TTS_LANGUAGE_TE
        elif target_lang.lower().startswith("en"):
            target_lang = settings.SARVAM_TTS_LANGUAGE_EN

        resolved_speaker = (speaker or settings.SARVAM_TTS_SPEAKER or "neha").lower().strip()
        resolved_pace = pace or settings.SARVAM_TTS_PACE or 1.0

        prepared = self.prepare_text_for_tts(text, target_lang=target_lang)
        if not prepared:
            raise ValueError("Empty text provided for synthesis.")

        chunks = self.chunk_text(prepared)
        url = f"{settings.SARVAM_BASE_URL.rstrip('/')}/text-to-speech"
        headers = self._get_headers()

        payload = {
            "inputs": chunks,
            "target_language_code": target_lang,
            "speaker": resolved_speaker,
            "pitch": 0,
            "pace": resolved_pace,
            "loudness": 1.5,
            "speech_sample_rate": 22050,
            "enable_preprocessing": True,
            "model": settings.SARVAM_TTS_MODEL or "bulbul:v3",
        }

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload, headers=headers)
            if resp.status_code != 200:
                raise RuntimeError(f"Sarvam TTS API failed ({resp.status_code}): {resp.text}")

            data = resp.json()
            audios = data.get("audios") or []
            if not audios:
                raise RuntimeError("Sarvam TTS API returned no audio content.")

            # Combine audio segments
            decoded_segments = [base64.b64decode(a) for a in audios if a]
            if len(decoded_segments) == 1:
                return decoded_segments[0], f"sarvam_{resolved_speaker}"

            # Join multiple WAV segments cleanly
            combined_wav = self._join_wav_segments(decoded_segments)
            return combined_wav, f"sarvam_{resolved_speaker}"

    def _join_wav_segments(self, segments: List[bytes]) -> bytes:
        """
        Joins multiple WAV audio buffers into a single playable WAV stream.
        """
        if not segments:
            return b""
        if len(segments) == 1:
            return segments[0]

        try:
            sample_rate = 22050
            channels = 1
            sample_width = 2
            combined_frames = bytearray()

            for seg in segments:
                try:
                    with wave.open(io.BytesIO(seg), "rb") as wf:
                        sample_rate = wf.getframerate()
                        channels = wf.getnchannels()
                        sample_width = wf.getsampwidth()
                        combined_frames.extend(wf.readframes(wf.getnframes()))
                except Exception:
                    # If raw PCM or non-WAV container, append directly
                    combined_frames.extend(seg)

            out_io = io.BytesIO()
            with wave.open(out_io, "wb") as wf:
                wf.setnchannels(channels)
                wf.setsampwidth(sample_width)
                wf.setframerate(sample_rate)
                wf.writeframes(combined_frames)
            return out_io.getvalue()
        except Exception as e:
            logger.warning(f"Could not join WAV segments: {e}. Returning first segment.")
            return segments[0]

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        language_code: Optional[str] = "unknown",
    ) -> Dict[str, Any]:
        """
        Transcribes audio using Sarvam Saaras STT model.
        Returns dict with keys: transcript, language, language_code.
        """
        if not self.is_configured:
            raise ValueError("Sarvam API key is not configured for STT.")

        url = f"{settings.SARVAM_BASE_URL.rstrip('/')}/speech-to-text"
        headers = {"api-subscription-key": settings.SARVAM_API_KEY.strip()}

        lang = language_code or "unknown"
        if lang.startswith("te"):
            lang = "te-IN"
        elif lang.startswith("en"):
            lang = "en-IN"

        files = {
            "file": (filename, audio_bytes, "audio/wav"),
        }
        data = {
            "model": settings.SARVAM_STT_MODEL or "saaras:v4",
            "language_code": lang,
        }

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, data=data, files=files, headers=headers)
            if resp.status_code != 200:
                raise RuntimeError(f"Sarvam STT API failed ({resp.status_code}): {resp.text}")

            result = resp.json()
            transcript = result.get("transcript", "").strip()
            detected_lang = result.get("language_code", "te-IN")
            short_lang = "te" if "te" in detected_lang.lower() else "en"
            return {
                "text": transcript,
                "transcript": transcript,
                "language": short_lang,
                "language_code": detected_lang,
                "provider": "sarvam",
            }


sarvam_service = SarvamService()
