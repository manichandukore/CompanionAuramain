import io
import json
import base64
import wave
import pytest
from unittest.mock import patch, MagicMock
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.sarvam_service import sarvam_service
from app.services.aura_service import aura_service


def create_dummy_wav(duration_sec=0.1, sample_rate=16000) -> bytes:
    wav_io = io.BytesIO()
    with wave.open(wav_io, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * int(sample_rate * duration_sec))
    return wav_io.getvalue()


def test_prepare_text_for_tts_cleaning():
    raw = "**నమస్తే!** [చూడండి](http://example.com) • మీ మందుల వివరాలు: `Atorvastatin 10mg` # ఆరోగ్యం"
    cleaned = sarvam_service.prepare_text_for_tts(raw)
    assert "**" not in cleaned
    assert "http" not in cleaned
    assert "#" not in cleaned
    assert "నమస్తే" in cleaned
    assert "Atorvastatin 10mg" in cleaned


def test_prepare_text_chunking():
    sentence = "ఈరోజు ఉదయం మీరు మీ మందులను సకాలంలో తీసుకున్నారు. "
    long_text = sentence * 15
    chunks = sarvam_service.chunk_text(long_text, max_len=200)
    assert isinstance(chunks, list)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 250


def test_sarvam_tts_synthesis_mocked():
    dummy_wav = create_dummy_wav()
    b64_audio = base64.b64encode(dummy_wav).decode("utf-8")

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"audios": [b64_audio]}

    with patch.object(settings, "SARVAM_API_KEY", "test_sarvam_key"):
        with patch("httpx.Client.post", return_value=mock_resp) as mock_post:
            audio_bytes, engine = sarvam_service.synthesize_speech(
                text="నమస్తే అనిత గారు, మీ ఆరోగ్యం ఎలా ఉంది?",
                target_lang="te-IN",
            )
            assert engine == "sarvam_neha"
            assert len(audio_bytes) > 0
            assert mock_post.called

            call_kwargs = mock_post.call_args[1]
            payload = call_kwargs["json"]
            assert payload["target_language_code"] == "te-IN"
            assert payload["speaker"] == "neha"
            assert payload["model"] == "bulbul:v3"


def test_sarvam_stt_transcription_mocked():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "transcript": "నాకు తలనొప్పిగా ఉంది",
        "language_code": "te-IN",
    }

    dummy_wav = create_dummy_wav()
    with patch.object(settings, "SARVAM_API_KEY", "test_sarvam_key"):
        with patch("httpx.Client.post", return_value=mock_resp) as mock_post:
            result = sarvam_service.transcribe_audio(
                audio_bytes=dummy_wav,
                filename="test.wav",
                language_code="te-IN",
            )
            assert result["transcript"] == "నాకు తలనొప్పిగా ఉంది"
            assert result["language"] == "te"
            assert mock_post.called


def test_aura_generate_speech_sarvam_engine():
    dummy_wav = create_dummy_wav()
    with patch.object(settings, "SARVAM_API_KEY", "test_sarvam_key"):
        with patch.object(settings, "TTS_PROVIDER", "sarvam"):
            with patch.object(
                sarvam_service,
                "synthesize_speech",
                return_value=(dummy_wav, "sarvam_neha"),
            ) as mock_synth:
                audio_bytes, engine = aura_service.generate_speech_with_engine(
                    text="మీ మందుల షెడ్యూల్ వివరాలు ఇక్కడ ఉన్నాయి",
                    language="te-IN",
                )
                assert engine == "sarvam_neha"
                assert audio_bytes == dummy_wav
                mock_synth.assert_called_once()


def test_aura_tts_endpoint_direct():
    from app.api.v1.endpoints.aura_routes import aura_voice_speak, AuraSpeakRequest
    mock_user = MagicMock()
    mock_user.id = "user-123"
    mock_db = MagicMock()

    dummy_wav = create_dummy_wav()
    with patch.object(
        aura_service,
        "generate_speech_with_engine",
        return_value=(dummy_wav, "sarvam_neha"),
    ):
        req = AuraSpeakRequest(text="నమస్తే అనిత గారు", language="te-IN")
        resp = aura_voice_speak(payload=req, current_user=mock_user, db=mock_db)
        assert resp.status_code == 200
        assert resp.headers.get("X-TTS-Engine") == "sarvam_neha"
        assert resp.media_type == "audio/wav"
        assert resp.body == dummy_wav
