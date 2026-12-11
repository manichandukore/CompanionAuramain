import crypto from 'node:crypto';
import dotenv from 'dotenv';

dotenv.config();

const ALLOWED_GROQ_HOSTS = new Set(['api.groq.com']);
const ALLOWED_SARVAM_HOSTS = new Set(['api.sarvam.ai']);
const ALLOWED_BREVO_HOSTS = new Set(['api.brevo.com']);

function resolveSafeHttpsBaseUrl(
  rawValue: string | undefined,
  fallbackUrl: string,
  allowedHosts: Set<string>
): string {
  const candidate = (rawValue || '').trim() || fallbackUrl;
  try {
    const parsed = new URL(candidate);
    if (parsed.protocol !== 'https:' || !allowedHosts.has(parsed.hostname.toLowerCase())) {
      return fallbackUrl;
    }
    return parsed.toString().replace(/\/+$/, '');
  } catch {
    return fallbackUrl;
  }
}

function parseBool(value: string | undefined, defaultValue: boolean): boolean {
  if (value === undefined || value === '') return defaultValue;
  return value.trim().toLowerCase() === 'true';
}

function parseNumber(value: string | undefined, defaultValue: number): number {
  const n = Number(value);
  return Number.isFinite(n) ? n : defaultValue;
}

const EPHEMERAL_FALLBACK_SECRET = crypto.randomBytes(32).toString('hex');

export const serverConfig = {
  appName: process.env.APP_NAME || 'Senior Sathi API',
  appEnv: process.env.APP_ENV || process.env.NODE_ENV || 'development',
  port: parseNumber(process.env.PORT, 3000),
  apiPrefix: process.env.API_V1_PREFIX || '/api/v1',

  // Auth signing key (uses env SECRET_KEY or cryptographically secure ephemeral fallback)
  jwtSecret: (process.env.SECRET_KEY || '').trim() || EPHEMERAL_FALLBACK_SECRET,
  accessTokenExpireMinutes: parseNumber(process.env.ACCESS_TOKEN_EXPIRE_MINUTES, 1440),

  // Gemini API (server-side only)
  get geminiApiKey(): string {
    return (process.env.GEMINI_API_KEY || '').trim();
  },

  // Groq LLM & Whisper STT
  llmProvider: (process.env.LLM_PROVIDER || 'groq').trim().toLowerCase(),
  get llmApiKey(): string {
    return (process.env.LLM_API_KEY || '').trim();
  },
  llmModel: (process.env.LLM_MODEL || 'llama-3.3-70b-versatile').trim(),
  llmBaseUrl: resolveSafeHttpsBaseUrl(
    process.env.LLM_BASE_URL,
    'https://api.groq.com/openai/v1',
    ALLOWED_GROQ_HOSTS
  ),
  sttProvider: (process.env.STT_PROVIDER || 'groq').trim().toLowerCase(),
  sttModel: (process.env.STT_MODEL || 'whisper-large-v3').trim(),

  // Sarvam AI TTS & STT
  ttsProvider: (process.env.TTS_PROVIDER || 'sarvam').trim().toLowerCase(),
  ttsLanguage: (process.env.TTS_LANGUAGE || 'te-IN').trim(),
  get sarvamApiKey(): string {
    return (process.env.SARVAM_API_KEY || '').trim();
  },
  sarvamBaseUrl: resolveSafeHttpsBaseUrl(
    process.env.SARVAM_BASE_URL,
    'https://api.sarvam.ai',
    ALLOWED_SARVAM_HOSTS
  ),
  sarvamTtsModel: (process.env.SARVAM_TTS_MODEL || 'bulbul:v3').trim(),
  sarvamTtsSpeaker: (process.env.SARVAM_TTS_SPEAKER || 'neha').trim().toLowerCase(),
  sarvamTtsLanguageTe: (process.env.SARVAM_TTS_LANGUAGE_TE || 'te-IN').trim(),
  sarvamTtsLanguageHi: (process.env.SARVAM_TTS_LANGUAGE_HI || 'hi-IN').trim(),
  sarvamTtsLanguageEn: (process.env.SARVAM_TTS_LANGUAGE_EN || 'en-IN').trim(),
  sarvamTtsPace: Math.min(2.0, Math.max(0.5, parseNumber(process.env.SARVAM_TTS_PACE, 1.0))),
  sarvamSttModel: (process.env.SARVAM_STT_MODEL || 'saaras:v4').trim(),

  // Aura flags
  auraEnabled: parseBool(process.env.AURA_ENABLED, true),
  auraConfirmWrites: parseBool(process.env.AURA_CONFIRM_WRITES, true),
  auraVoiceEnabled: parseBool(process.env.AURA_VOICE_ENABLED, true),
  auraConversationEnabled: parseBool(process.env.AURA_CONVERSATION_ENABLED, true),

  // Brevo Email
  brevoApiUrl: resolveSafeHttpsBaseUrl(
    'https://api.brevo.com/v3/smtp/email',
    'https://api.brevo.com/v3/smtp/email',
    ALLOWED_BREVO_HOSTS
  ),
  get brevoApiKey(): string {
    return (process.env.BREVO_API_KEY || '').trim();
  },
  brevoSenderName: (process.env.BREVO_SENDER_NAME || 'Senior Sathi Emergency Response').trim(),
  get brevoSenderEmail(): string {
    return (process.env.BREVO_SENDER_EMAIL || '').trim();
  },
  get brevoEnabled(): boolean {
    return parseBool(process.env.BREVO_ENABLED, false);
  },
};

export function getIntegrationStatus() {
  return {
    geminiConfigured: Boolean(serverConfig.geminiApiKey),
    groqLlmConfigured: Boolean(serverConfig.llmApiKey),
    groqSttConfigured: Boolean(serverConfig.llmApiKey),
    sarvamConfigured: Boolean(serverConfig.sarvamApiKey),
    multilingualTtsConfigured: true,
    brevoConfigured: Boolean(
      serverConfig.brevoEnabled && serverConfig.brevoApiKey && serverConfig.brevoSenderEmail
    ),
  };
}
