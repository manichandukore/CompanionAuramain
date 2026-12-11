from datetime import datetime, timezone
from app.core.config import settings
from app.core.database import check_db_connectivity
from app.schemas.health import DatabaseHealth, SystemHealthResponse, HealthResponse, VoiceIntegrations
from app.services.base import BaseService


class HealthService(BaseService):
    @staticmethod
    def get_quick_health() -> HealthResponse:
        """Lightweight liveness probe."""
        return HealthResponse(
            status="healthy",
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    @staticmethod
    def get_system_health() -> SystemHealthResponse:
        """Comprehensive system diagnostics inspecting database connectivity and latency."""
        from app.agents.aura.llm_client import groq_client
        from app.services.sarvam_service import sarvam_service

        db_info = check_db_connectivity()
        db_health = DatabaseHealth(
            connected=db_info["connected"],
            dialect=db_info["dialect"],
            latency_ms=db_info["latencyMs"],
            error=db_info["error"],
        )
        system_status = "healthy" if db_info["connected"] else "degraded"
        sarvam_configured = sarvam_service.is_configured

        return SystemHealthResponse(
            status=system_status,
            app=settings.APP_NAME,
            version=settings.APP_VERSION,
            environment=settings.APP_ENV,
            timestamp=datetime.now(timezone.utc).isoformat(),
            database=db_health,
            integrations=VoiceIntegrations(
                groq_stt_configured=groq_client.is_stt_configured,
                gemini_configured=False,
                sarvam_configured=sarvam_configured,
                multilingual_tts_configured=(
                    sarvam_configured and settings.TTS_PROVIDER.lower() == "sarvam"
                ),
            ),
        )


health_service = HealthService()

