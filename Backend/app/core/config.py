import json
import os
from pathlib import Path
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application Info
    APP_NAME: str = "Senior Sathi API"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    API_V1_PREFIX: str = "/api/v1"

    # CORS Settings
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # Database Configuration
    DATABASE_URL: str = "sqlite:///./senior_sathi.db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # Authentication & Security
    SECRET_KEY: str = "senior-sathi-clinical-jwt-secret-key-super-secure-eldercare-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # 30 minutes
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7     # 7 days
    REFRESH_TOKEN_COOKIE_NAME: str = "senior_sathi_refresh_token"
    COOKIE_SECURE: bool = False             # Set to True in HTTPS production
    COOKIE_SAMESITE: str = "lax"
    PASSWORD_RESET_EXPIRE_MINUTES: int = 15

    # Rate Limiting
    AUTH_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 300  # 5 minutes

    # Timezone & Background Scheduler
    TIMEZONE: str = "Asia/Kolkata"
    SCHEDULER_ENABLED: bool = True

    # Medical Report & Document Storage
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB
    MAX_REPORT_PAGES: int = 10                     # Page limit for PDFs
    ALLOWED_REPORT_EXTENSIONS: List[str] = [".pdf", ".jpg", ".jpeg", ".png"]
    ALLOWED_REPORT_MIME_TYPES: List[str] = [
        "application/pdf",
        "image/jpeg",
        "image/png",
    ]

    # LLM & Aura AI Settings (Groq provider integration)
    LLM_PROVIDER: str = "groq"
    LLM_MODEL: str = "openai/gpt-oss-20b"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.groq.com/openai/v1"

    # Speech-to-Text (STT) Settings
    STT_PROVIDER: str = "groq"
    STT_MODEL: str = "whisper-large-v3"

    # Text-to-Speech (TTS) Settings
    TTS_PROVIDER: str = "sarvam"
    TTS_LANGUAGE: str = "te-IN"

    # Sarvam AI Voice Settings (Bulbul v3 TTS & Saaras STT)
    SARVAM_API_KEY: str = ""
    SARVAM_BASE_URL: str = "https://api.sarvam.ai"
    SARVAM_TTS_MODEL: str = "bulbul:v3"
    SARVAM_TTS_SPEAKER: str = "neha"
    SARVAM_TTS_LANGUAGE_TE: str = "te-IN"
    SARVAM_TTS_LANGUAGE_EN: str = "en-IN"
    SARVAM_TTS_PACE: float = 1.0
    SARVAM_STT_MODEL: str = "saaras:v4"

    # Aura Feature Toggles
    AURA_ENABLED: bool = True
    AURA_CONFIRM_WRITES: bool = True
    AURA_VOICE_ENABLED: bool = True
    AURA_CONVERSATION_ENABLED: bool = True

    # Brevo (Sendinblue) Transactional Email Service
    BREVO_API_KEY: str = ""
    BREVO_SENDER_NAME: str = "Senior Sathi Emergency Response"
    BREVO_SENDER_EMAIL: str = "alerts@seniorsathi.com"
    BREVO_ENABLED: bool = True

    model_config = SettingsConfigDict(
        env_file=(
            str(Path(__file__).resolve().parent.parent.parent / ".env")
            if (Path(__file__).resolve().parent.parent.parent / ".env").exists()
            else ".env"
        ),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
