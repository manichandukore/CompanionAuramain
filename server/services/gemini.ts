import { GoogleGenAI, ThinkingLevel } from '@google/genai';
import { serverConfig } from '../config.ts';

let cachedAi: GoogleGenAI | null = null;
let cachedTtsAi: GoogleGenAI | null = null;
let cachedKey = '';

function getGeminiClient(): GoogleGenAI | null {
  const apiKey = serverConfig.geminiApiKey;
  if (!apiKey) return null;
  if (!cachedAi || cachedKey !== apiKey) {
    cachedKey = apiKey;
    cachedAi = new GoogleGenAI({
      apiKey,
      httpOptions: {
        headers: {
          'User-Agent': 'aistudio-build',
        },
      },
    });
    cachedTtsAi = new GoogleGenAI({
      apiKey,
      apiVersion: 'v1beta',
      httpOptions: {
        headers: {
          'User-Agent': 'aistudio-build',
        },
      },
    });
  }
  return cachedAi;
}

function getGeminiTtsClient(): GoogleGenAI | null {
  getGeminiClient();
  return cachedTtsAi;
}

export function isGeminiConfigured(): boolean {
  return Boolean(serverConfig.geminiApiKey);
}

export async function generateGeminiAuraReply(params: {
  systemInstruction: string;
  history: Array<{ sender: string; content: string }>;
  userMessage: string;
}): Promise<string> {
  const ai = getGeminiClient();
  if (!ai) {
    throw new Error('GEMINI_API_KEY is not configured.');
  }

  const contents = [
    ...params.history.slice(-10).map((m) => ({
      role: m.sender === 'user' ? 'user' : 'model',
      parts: [{ text: m.content }],
    })),
    {
      role: 'user',
      parts: [{ text: params.userMessage }],
    },
  ];

  const response = await ai.models.generateContent({
    model: 'gemini-4-hydrogen',
    contents,
    config: {
      systemInstruction: params.systemInstruction,
      thinkingConfig: { thinkingLevel: ThinkingLevel.LOW },
    },
  });

  const text = (response.text || '').trim();
  if (!text) {
    throw new Error('Gemini returned an empty response.');
  }
  return text;
}

export async function synthesizeWithGeminiTts(params: {
  text: string;
  language?: string;
}): Promise<{ audioBuffer: Buffer; engine: 'gemini_tts' } | null> {
  const ttsAi = getGeminiTtsClient();
  if (!ttsAi) return null;

  const cleanText = params.text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/[*_#`🚨•]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 1200);
  if (!cleanText) return null;

  const lang = (params.language || '').toLowerCase();
  const style = lang.startsWith('te')
    ? 'Warm, gentle, natural human Indian female caregiver speaking clear conversational Telugu with caring empathy'
    : lang.startsWith('hi')
      ? 'Warm, gentle, natural human Indian female caregiver speaking clear conversational Hindi with caring empathy'
      : 'Warm, gentle, natural human Indian female caregiver speaking clear, calm, empathetic conversational English';

  const response = await ttsAi.models.generateContent({
    model: 'gemini-3.8-flash-lite-tts',
    contents: [
      {
        role: 'user',
        parts: [
          {
            text: cleanText,
            speechMetadata: { style },
          } as any,
        ],
      },
    ],
    config: {
      responseModalities: ['AUDIO'],
      speechConfig: {
        voiceConfig: {
          prebuiltVoiceConfig: { voiceName: 'Kore' },
        },
      },
    },
  });

  const base64Audio = response.candidates?.[0]?.content?.parts?.[0]?.inlineData?.data;
  if (!base64Audio) return null;

  return {
    audioBuffer: Buffer.from(base64Audio, 'base64'),
    engine: 'gemini_tts',
  };
}

export async function transcribeWithGemini(params: {
  audioBuffer: Buffer;
  mimeType: string;
  languageHint?: string;
}): Promise<{ text: string; language: 'en' | 'te' | 'hi'; detectedLanguage: string; provider: 'gemini' }> {
  const ai = getGeminiClient();
  if (!ai) {
    throw new Error('GEMINI_API_KEY is not configured.');
  }

  const safeMime = (params.mimeType || 'audio/webm').split(';')[0].trim() || 'audio/webm';
  const langNote =
    params.languageHint === 'te'
      ? 'The speaker is speaking Telugu. Transcribe accurately in Telugu script.'
      : params.languageHint === 'hi'
        ? 'The speaker is speaking Hindi. Transcribe accurately in Hindi Devanagari script.'
        : params.languageHint === 'en'
          ? 'The speaker is speaking English. Transcribe accurately in English.'
          : 'The speaker is speaking English, Telugu, or Hindi. Transcribe accurately in the spoken language script (English, Telugu తెలుగు, or Hindi हिन्दी).';

  const response = await ai.models.generateContent({
    model: 'gemini-3.5-transcribe',
    contents: [
      {
        inlineData: {
          mimeType: safeMime,
          data: params.audioBuffer.toString('base64'),
        },
      },
      {
        text: `${langNote} Output ONLY the exact spoken transcript with no commentary.`,
      },
    ],
  });

  const text = (response.text || '').trim();
  const isTe = /[\u0C00-\u0C7F]/.test(text);
  const isHi = /[\u0900-\u097F]/.test(text);
  const language: 'en' | 'te' | 'hi' = isTe ? 'te' : isHi ? 'hi' : params.languageHint === 'te' ? 'te' : params.languageHint === 'hi' ? 'hi' : 'en';

  return {
    text,
    language,
    detectedLanguage: language === 'te' ? 'telugu' : language === 'hi' ? 'hindi' : 'english',
    provider: 'gemini',
  };
}
