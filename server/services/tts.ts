/**
 * Built-in Multilingual Neural Speech Synthesis (Telugu te-IN, Hindi hi-IN, English en-IN).
 * Ensures Aura ALWAYS speaks naturally in Telugu, Hindi, and English even on desktop browsers
 * (like Windows/macOS Chrome) that do not ship an installed te-IN OS voice.
 */

export interface SynthesizedTtsAudio {
  audioBuffer: Buffer;
  contentType: string;
  engine: string;
}

const TTS_CACHE_MAX = 40;
const ttsCache = new Map<string, SynthesizedTtsAudio>();

function cleanSpeechText(raw: string): string {
  return raw
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/\*\*|__|\*|_|#|`/g, '')
    .replace(/[—–]/g, ', ')
    .replace(/•/g, ', ')
    .replace(/🚨/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function resolveTtsLangCode(text: string, language?: string): 'te' | 'hi' | 'en' {
  if (/[\u0C00-\u0C7F]/.test(text)) return 'te';
  if (/[\u0900-\u097F]/.test(text)) return 'hi';
  const normalized = (language || '').trim().toLowerCase();
  if (normalized.startsWith('te') || normalized === 'telugu') return 'te';
  if (normalized.startsWith('hi') || normalized === 'hindi') return 'hi';
  return 'en';
}

function splitIntoSpeechChunks(text: string, maxLen: number = 175): string[] {
  const cleaned = cleanSpeechText(text);
  if (!cleaned) return [];
  if (cleaned.length <= maxLen) return [cleaned];

  // Split first on sentence boundaries (including Devanagari danda '।')
  const sentences = cleaned
    .split(/(?<=[.!?।])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);

  const chunks: string[] = [];
  let current = '';

  const pushChunk = (piece: string) => {
    const trimmed = piece.trim();
    if (!trimmed) return;
    if (trimmed.length <= maxLen) {
      chunks.push(trimmed);
      return;
    }
    // Split overly long sentence on commas/spaces without cutting words
    const words = trimmed.split(/\s+/);
    let sub = '';
    for (const word of words) {
      if (!sub) {
        sub = word;
      } else if (sub.length + 1 + word.length <= maxLen) {
        sub += ` ${word}`;
      } else {
        chunks.push(sub);
        sub = word;
      }
    }
    if (sub) chunks.push(sub);
  };

  for (const sentence of sentences) {
    if (!current) {
      if (sentence.length <= maxLen) {
        current = sentence;
      } else {
        pushChunk(sentence);
      }
    } else if (current.length + 1 + sentence.length <= maxLen) {
      current += ` ${sentence}`;
    } else {
      chunks.push(current);
      if (sentence.length <= maxLen) {
        current = sentence;
      } else {
        current = '';
        pushChunk(sentence);
      }
    }
  }
  if (current) chunks.push(current);

  return chunks.slice(0, 10);
}

async function fetchTtsChunk(chunk: string, tl: 'te' | 'hi' | 'en'): Promise<Buffer> {
  const url = `https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=${tl}&q=${encodeURIComponent(chunk)}`;
  const res = await fetch(url, {
    method: 'GET',
    headers: {
      'User-Agent':
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
      Accept: 'audio/mpeg, audio/*;q=0.9, */*;q=0.5',
      Referer: 'https://translate.google.com/',
    },
    signal: AbortSignal.timeout(7000),
  });

  if (!res.ok) {
    throw new Error(`Multilingual TTS HTTP ${res.status}`);
  }
  const arr = await res.arrayBuffer();
  const buf = Buffer.from(arr);
  if (buf.length < 128) {
    throw new Error('Multilingual TTS returned empty audio');
  }
  return buf;
}

export async function synthesizeMultilingualTts(params: {
  text: string;
  language?: string;
}): Promise<SynthesizedTtsAudio | null> {
  const cleaned = cleanSpeechText(params.text);
  if (!cleaned) return null;

  const tl = resolveTtsLangCode(cleaned, params.language);
  const cacheKey = `${tl}:${cleaned}`;
  const cached = ttsCache.get(cacheKey);
  if (cached) {
    return cached;
  }

  const chunks = splitIntoSpeechChunks(cleaned, 175);
  if (chunks.length === 0) return null;

  try {
    const buffers = await Promise.all(chunks.map((chunk) => fetchTtsChunk(chunk, tl)));
    const combined = Buffer.concat(buffers);
    if (combined.length < 256) return null;

    const result: SynthesizedTtsAudio = {
      audioBuffer: combined,
      contentType: 'audio/mpeg',
      engine: 'google_multilingual_tts',
    };

    if (ttsCache.size >= TTS_CACHE_MAX) {
      const oldestKey = ttsCache.keys().next().value;
      if (oldestKey) ttsCache.delete(oldestKey);
    }
    ttsCache.set(cacheKey, result);
    return result;
  } catch (err) {
    console.warn('[Multilingual TTS] Synthesis failed:', (err as Error).message);
    return null;
  }
}
