import { serverConfig } from '../config.ts';
import { detectLanguage } from './groq.ts';
import type { AuraLanguage } from './groq.ts';

const MAX_SARVAM_CHUNK_LENGTH = 480;

function prepareTextForTts(text: string, targetLang: string): string {
  if (!text) return '';
  let cleaned = text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[*_`#]/g, '')
    .replace(/•\s*/g, ', ')
    .replace(/[🛡️🩺💊📅🏥📝⚡⚠️🚨]/g, '');

  if (targetLang.toLowerCase().startsWith('te') || targetLang.toLowerCase().startsWith('hi')) {
    cleaned = cleaned.replace(/(\d+)\s*\/\s*10/g, '$1 out of 10');
  }
  return cleaned.replace(/\n+/g, '. ').replace(/\s+/g, ' ').trim();
}

function chunkText(text: string, maxLen = MAX_SARVAM_CHUNK_LENGTH): string[] {
  if (text.length <= maxLen) return [text];
  const sentences = text.split(/(?<=[.!?।॥])\s+/);
  const chunks: string[] = [];
  let current = '';

  for (const raw of sentences) {
    const s = raw.trim();
    if (!s) continue;
    if (current.length + s.length + 1 <= maxLen) {
      current = current ? `${current} ${s}` : s;
    } else {
      if (current) chunks.push(current);
      current = s.length > maxLen ? s.slice(0, maxLen) : s;
    }
  }
  if (current) chunks.push(current);
  return chunks.length ? chunks : [text.slice(0, maxLen)];
}

export async function synthesizeWithSarvam(params: {
  text: string;
  language?: string;
}): Promise<{ audioBuffer: Buffer; engine: string } | null> {
  if (!serverConfig.sarvamApiKey) return null;

  let targetLang = serverConfig.sarvamTtsLanguageEn;
  const resolvedLang: AuraLanguage = params.language
    ? params.language.toLowerCase().startsWith('te')
      ? 'te'
      : params.language.toLowerCase().startsWith('hi')
        ? 'hi'
        : 'en'
    : detectLanguage(params.text);

  if (resolvedLang === 'te') {
    targetLang = serverConfig.sarvamTtsLanguageTe;
  } else if (resolvedLang === 'hi') {
    targetLang = serverConfig.sarvamTtsLanguageHi;
  } else {
    targetLang = serverConfig.sarvamTtsLanguageEn;
  }

  const prepared = prepareTextForTts(params.text, targetLang);
  if (!prepared) return null;

  const chunks = chunkText(prepared);
  const speaker = serverConfig.sarvamTtsSpeaker || 'neha';

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 30000);
  const response = await fetch(`${serverConfig.sarvamBaseUrl}/text-to-speech`, {
    method: 'POST',
    headers: {
      'api-subscription-key': serverConfig.sarvamApiKey,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      inputs: chunks,
      target_language_code: targetLang,
      speaker,
      pitch: 0,
      pace: serverConfig.sarvamTtsPace,
      loudness: 1.5,
      speech_sample_rate: 22050,
      enable_preprocessing: true,
      model: serverConfig.sarvamTtsModel,
    }),
    signal: controller.signal,
  });
  clearTimeout(timeoutId);

  if (!response.ok) {
    const errText = await response.text().catch(() => '');
    throw new Error(`Sarvam TTS failed (${response.status}): ${errText.slice(0, 200)}`);
  }

  const data = (await response.json()) as { audios?: string[] };
  const firstAudio = data.audios?.find(Boolean);
  if (!firstAudio) {
    throw new Error('Sarvam TTS returned no audio segments.');
  }

  return {
    audioBuffer: Buffer.from(firstAudio, 'base64'),
    engine: `sarvam_${speaker}`,
  };
}

export async function transcribeWithSarvam(params: {
  audioBuffer: Buffer;
  filename: string;
  mimeType: string;
  language?: string;
}): Promise<{ text: string; language: AuraLanguage; detectedLanguage: string; provider: 'sarvam' }> {
  if (!serverConfig.sarvamApiKey) {
    throw new Error('SARVAM_API_KEY is not configured.');
  }

  const formData = new FormData();
  const blob = new Blob([new Uint8Array(params.audioBuffer)], {
    type: params.mimeType || 'audio/wav',
  });
  formData.append('file', blob, params.filename || 'recording.wav');
  formData.append('model', serverConfig.sarvamSttModel);

  let langCode = 'unknown';
  if (params.language?.toLowerCase().startsWith('te')) langCode = 'te-IN';
  else if (params.language?.toLowerCase().startsWith('hi')) langCode = 'hi-IN';
  else if (params.language?.toLowerCase().startsWith('en')) langCode = 'en-IN';
  formData.append('language_code', langCode);

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 30000);
  const response = await fetch(`${serverConfig.sarvamBaseUrl}/speech-to-text`, {
    method: 'POST',
    headers: {
      'api-subscription-key': serverConfig.sarvamApiKey,
    },
    body: formData,
    signal: controller.signal,
  });
  clearTimeout(timeoutId);

  if (!response.ok) {
    const errText = await response.text().catch(() => '');
    throw new Error(`Sarvam STT failed (${response.status}): ${errText.slice(0, 200)}`);
  }

  const result = (await response.json()) as { transcript?: string; language_code?: string };
  const text = (result.transcript || '').trim();
  const rawCode = (result.language_code || '').toLowerCase();
  const shortLang: AuraLanguage = rawCode.includes('te')
    ? 'te'
    : rawCode.includes('hi')
      ? 'hi'
      : detectLanguage(text);

  return {
    text,
    language: shortLang,
    detectedLanguage: shortLang === 'te' ? 'telugu' : shortLang === 'hi' ? 'hindi' : 'english',
    provider: 'sarvam',
  };
}
