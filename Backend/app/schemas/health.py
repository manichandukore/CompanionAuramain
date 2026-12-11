from typing import Optional
from app.schemas.base import CamelModel


class DatabaseHealth(CamelModel):
    connected: bool
    dialect: str
    latency_ms: float
    error: Optional[str] = None


class VoiceIntegrations(CamelModel):
    groq_stt_configured: bool
    gemini_configured: bool
    sarvam_configured: bool
    multilingual_tts_configured: bool


class SystemHealthResponse(CamelModel):
    status: str
    app: str
    version: str
    environment: str
    timestamp: str
    database: DatabaseHealth
    integrations: VoiceIntegrations


class HealthResponse(CamelModel):
    status: str
    timestamp: str

