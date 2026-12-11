from unittest.mock import patch

from app.core.config import settings


def test_health_endpoint_reports_configured_voice_providers(client):
    with (
        patch.object(settings, "LLM_API_KEY", "test-groq-key"),
        patch.object(settings, "SARVAM_API_KEY", "test-sarvam-key"),
        patch.object(settings, "TTS_PROVIDER", "sarvam"),
    ):
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    integrations = response.json()["integrations"]
    assert integrations["groqSttConfigured"] is True
    assert integrations["geminiConfigured"] is False
    assert integrations["sarvamConfigured"] is True
    assert integrations["multilingualTtsConfigured"] is True
