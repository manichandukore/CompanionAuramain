import { auraService } from '../services/aura.service';
import { apiClient } from '../services/api';

import type { AuraLanguage, AuraLanguagePreference } from '../types';

const ROMAN_TELUGU_STRONG = new Set([
  'talanoppi',
  'talnoppi',
  'gunde',
  'noppi',
  'jwaram',
  'daggu',
  'jalubu',
  'mandulu',
  'vesukovali',
  'veskovali',
  'vesukovala',
  'chupinchandi',
  'cheppandi',
  'cheyandi',
  'pettandi',
  'kavali',
  'naaku',
  'naku',
  'eeroju',
  'bhojanam',
  'tarvata',
  'kaalu',
  'kadupu',
  'veepu',
  'mokalu',
  'mokali',
  'garu',
  'telugu',
  'telugulo',
  'cheyi',
  'cheyyi',
  'unnaru',
  'unnanu',
  'bagunnara',
  'matladu',
  'matladandi',
  'namaskaram',
]);

const ROMAN_HINDI_STRONG = new Set([
  'mujhe',
  'mujhko',
  'mera',
  'mere',
  'meri',
  'dard',
  'bukhar',
  'bukhaar',
  'khansi',
  'khaansi',
  'jukam',
  'zukaam',
  'dawai',
  'dawaiya',
  'dawaiyan',
  'dava',
  'davaai',
  'goli',
  'goliya',
  'kamar',
  'ghutne',
  'ghutna',
  'pet',
  'seene',
  'chhati',
  'sar',
  'chakkar',
  'neend',
  'thakan',
  'aaj',
  'bataiye',
  'batao',
  'dikhao',
  'dikhaiye',
  'lena',
  'leni',
  'khana',
  'khaana',
  'kaise',
  'kaisa',
  'kaisi',
  'kya',
  'hai',
  'hain',
  'hoon',
  'hu',
  'mein',
  'nahi',
  'nahin',
  'kripya',
  'dhanyavaad',
  'shukriya',
]);

/**
 * Automatically detects whether text is Telugu, Hindi (Devanagari or Hinglish), or English.
 */
export function detectMessageLanguage(text?: string): AuraLanguage {
  if (!text) return 'en';
  if (/[\u0c00-\u0c7f]/.test(text)) {
    return 'te';
  }
  if (/[\u0900-\u097f]/.test(text)) {
    return 'hi';
  }
  const tokens = text.toLowerCase().match(/[a-z]+/g) || [];
  let teScore = 0;
  let hiScore = 0;
  for (const t of tokens) {
    if (ROMAN_TELUGU_STRONG.has(t)) teScore += 1;
    if (ROMAN_HINDI_STRONG.has(t)) hiScore += 1;
  }
  if (teScore > 0 && teScore >= hiScore) return 'te';
  if (hiScore >= 2) return 'hi';
  if (
    hiScore === 1 &&
    tokens.some((t) =>
      ['dard', 'bukhar', 'bukhaar', 'dawai', 'dawaiya', 'dawaiyan', 'mujhe', 'bataiye', 'dikhaiye', 'chakkar', 'ghutne', 'seene', 'kamar'].includes(t)
    )
  ) {
    return 'hi';
  }
  return 'en';
}

const HARMLESS_EMERGENCY_NAV_REGEX =
  /\b(open|show|view|add|edit|list|update|delete|remove|manage|check|who\s+is|what\s+are)\s+(my\s+|the\s+)?emergency\s+contacts?\b|\bemergency\s+contacts?\s+(page|screen|list|tab|section)\b/i;

const EMERGENCY_TEXT_REGEX =
  /(\bsos\b|\bheart\s*(pain|ache|attack|hurts|hurting)\b|\bheartache\b|\bpain\s+in\s+(my\s+|the\s+)?(heart|chest)\b|\bchest\s*(pain|tightness|pressure|discomfort|hurts|burning)\b|\bcardiac\b|\bcannot\s+breathe\b|\bcan't\s+breathe\b|\bdifficulty\s+breathing\b|\bshortness\s+of\s+breath\b|\bfainted\b|\bfainting\b|\bunconscious\b|\bpassed\s+out\b|\bfell\s+down\b|\bsevere\s+bleeding\b|\bcall\s+(an?\s+)?ambulance\b|\bmedical\s+emergency\b|\bthis\s+is\s+(an?\s+)?emergency\b|\bhelp\s+me\b|\bstroke\b|గుండె.{0,15}(నొప్పి|పోటు|మంట|దడ|బరువు)|హార్ట్\s*(పెయిన్|అటాక్|నొప్పి)|ఛాతీ.{0,15}(నొప్పి|బరువు|మంట)|శ్వాస|ఊపిరి|అత్యవసర|ఎమర్జెన్సీ|అంబులెన్స్|కాపాడండి|పడిపోయా|స్పృహ|gunde.{0,12}noppi|chathi.{0,12}noppi|oopiri.{0,12}ledu|दिल.{0,12}(दर्द|दौरा|घबराहट)|सीने.{0,12}(दर्द|दबाव|जलन|जकड़न)|छाती.{0,12}दर्द|हार्ट\s*अटैक|सांस.{0,12}(नहीं|दिक्कत|तकलीफ|फूल)|बेहोश|गिर\s*(गया|गई)|बचाओ|आपातकाल|इमरजेंसी|एम्बुलेंस|seene.{0,12}dard|dil.{0,12}dard|saans.{0,12}(nahi|dikkat)|behosh|bachao|இதய\s*வலி|நெஞ்சு\s*வலி|அவசரம்|காப்பாற்றுங்கள்|ಎದೆ\s*ನೋವು|ಹೃದಯ\s*ನೋವು|നെഞ്ച്\s*വേദന|ഹൃദയ\s*വേദന)/i;

/**
 * Returns true if text/transcript represents an acute medical emergency in English, Telugu, Hindi, or other languages.
 */
export function isEmergencyPhrase(text?: string): boolean {
  if (!text) return false;
  const trimmed = text.trim();
  if (!trimmed) return false;
  if (HARMLESS_EMERGENCY_NAV_REGEX.test(trimmed)) return false;
  if (/\bemergency\b/i.test(trimmed) && !/\bcontact/i.test(trimmed)) return true;
  return EMERGENCY_TEXT_REGEX.test(trimmed);
}

const END_CONVERSATION_MEDICAL_GUARD_REGEX =
  /\b(medicine|medicines|medication|medications|pill|pills|tablet|tablets|dose|doses|reminder|reminders|pain|ache|fever|sugar|bp|pressure|doctor|appointment|dolo|metformin|mandulu|noppi|dawai|dawaiya|dard|bukhar)\b|మందు|నొప్పి|दवाई|दवाइयाँ|दर्द|बुखार/i;

const END_CONVERSATION_REGEX =
  /(\b(end|stop|close)\s+(the\s+|our\s+)?conversation\b|\bend\s+(the\s+|our\s+)?chat\b|\bstop\s+talking\b|\bthat'?s\s+all(\s+for\s+now)?\b|\bthat\s+is\s+all(\s+for\s+now)?\b|\bgood\s*bye\s*aura\b|\bbye\s*aura\b|\bsee\s+you\s+later\s*aura\b|సంభాషణ\s*ముగించు|ఇక\s*చాలు\s*ఆరా|ఆపు\s*ఆరా|ఇప్పటికి\s*చాలు|మాట్లాడటం\s*ఆపేయి|చాలు\s*ఆరా|ఇక\s*చాలు|ఇప్పటికి\s*చాలు\s*ఆరా|\binka\s*chalu\b|\bika\s*chalu\b|\bapu\s*aura\b|\bsambhashana\s*muginchu\b|\bmatladatam\s*apeyi\b|बात(चीत)?\s*बंद|बस\s*इतना\s*ही|अलविदा\s*आरा|अभी\s*के\s*लिए\s*काफी|बंद\s*करो\s*आरा|\bbaat\s*band\b|\bbas\s*itna\s*hi\b|\balvida\s*aura\b)/i;

/**
 * Returns true if text indicates an explicit command to end/close the active conversational session.
 * Strictly excludes medical or reminder requests containing the word 'stop' (e.g. "Stop my medicine reminder").
 */
export function isExplicitEndConversationPhrase(text?: string): boolean {
  if (!text) return false;
  const trimmed = text.trim();
  if (!trimmed) return false;
  if (END_CONVERSATION_MEDICAL_GUARD_REGEX.test(trimmed)) {
    return false;
  }
  return END_CONVERSATION_REGEX.test(trimmed);
}

export function isVoiceInputSupported(): boolean {
  if (typeof window === 'undefined') return false;
  const hasMediaRecorder =
    typeof navigator !== 'undefined' &&
    Boolean(navigator.mediaDevices?.getUserMedia) &&
    typeof MediaRecorder !== 'undefined';
  const hasSpeechRec = 'SpeechRecognition' in window || 'webkitSpeechRecognition' in window;
  return hasMediaRecorder || hasSpeechRec;
}

export function isSpeechSynthesisSupported(): boolean {
  return typeof window !== 'undefined' && 'speechSynthesis' in window;
}

export function isWakeWordSupported(): boolean {
  if (typeof window === 'undefined') return false;
  return Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);
}

export type MicPermissionState = 'granted' | 'prompt' | 'denied' | 'unsupported';

export async function getMicrophonePermissionStatus(): Promise<MicPermissionState> {
  if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
    return 'unsupported';
  }
  try {
    if (navigator.permissions && typeof navigator.permissions.query === 'function') {
      const result = await navigator.permissions.query({ name: 'microphone' as PermissionName });
      if (result.state === 'granted' || result.state === 'denied' || result.state === 'prompt') {
        return result.state;
      }
    }
  } catch {
    // Some browsers disallow querying microphone permission via Permissions API
  }
  return 'prompt';
}

export interface SpeakCallbacks {
  onStart?: () => void;
  onEnd?: () => void;
  onError?: (err: any) => void;
}

let activeAudioEl: HTMLAudioElement | null = null;
let activeAudioUrl: string | null = null;
let activeSpeakSessionId = 0;
let activeUtterance: SpeechSynthesisUtterance | null = null;
let activeSpeechWatchdog: number | null = null;

let cachedBackendSttAvailable: boolean | null = null;
let cachedBackendTtsAvailable: boolean | null = null;
let pendingCapabilityFetch: Promise<{ stt: boolean; tts: boolean }> | null = null;

async function fetchBackendVoiceCapabilities(): Promise<{ stt: boolean; tts: boolean }> {
  if (cachedBackendSttAvailable !== null && cachedBackendTtsAvailable !== null) {
    return { stt: cachedBackendSttAvailable, tts: cachedBackendTtsAvailable };
  }
  if (pendingCapabilityFetch) {
    return pendingCapabilityFetch;
  }
  pendingCapabilityFetch = (async () => {
    try {
      const response = await apiClient.get('/api/v1/health');
      const data = response.data as {
        integrations?: {
          groqSttConfigured?: boolean;
          geminiConfigured?: boolean;
          sarvamConfigured?: boolean;
          multilingualTtsConfigured?: boolean;
        };
      };
      const integ = data?.integrations;
      if (!integ) {
        cachedBackendSttAvailable = false;
        cachedBackendTtsAvailable = false;
        return { stt: false, tts: false };
      }
      cachedBackendSttAvailable = Boolean(
        integ?.groqSttConfigured || integ?.geminiConfigured || integ?.sarvamConfigured
      );
      cachedBackendTtsAvailable = Boolean(
        integ?.multilingualTtsConfigured || integ?.geminiConfigured || integ?.sarvamConfigured
      );
      return { stt: cachedBackendSttAvailable, tts: cachedBackendTtsAvailable };
    } catch {
      return { stt: false, tts: false };
    } finally {
      pendingCapabilityFetch = null;
    }
  })();
  return pendingCapabilityFetch;
}

if (typeof window !== 'undefined') {
  void fetchBackendVoiceCapabilities();
}

async function isBackendSttAvailable(): Promise<boolean> {
  const caps = await fetchBackendVoiceCapabilities();
  return caps.stt;
}

async function isBackendTtsAvailable(): Promise<boolean> {
  const caps = await fetchBackendVoiceCapabilities();
  return caps.tts;
}

export function unlockBrowserSpeech(): void {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;
  try {
    window.speechSynthesis.getVoices();
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
    }
  } catch {}
}

if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  try {
    window.speechSynthesis.getVoices();
    window.speechSynthesis.onvoiceschanged = () => {
      try {
        window.speechSynthesis.getVoices();
      } catch {}
    };
  } catch {}
}

export function stripSpeechMarkdown(text: string): string {
  return text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/http[s]?:\/\/\S+/g, '')
    .replace(/\*\*|__|\*|_|#|`/g, '')
    .replace(/[—–]/g, ', ')
    .replace(/•/g, ', ')
    .replace(/🚨/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function clearSpeechWatchdog(): void {
  if (activeSpeechWatchdog !== null && typeof window !== 'undefined') {
    window.clearTimeout(activeSpeechWatchdog);
    activeSpeechWatchdog = null;
  }
}

export function stopAllSpeech(): void {
  activeSpeakSessionId += 1;
  clearSpeechWatchdog();
  const hadUtterance = activeUtterance !== null;
  activeUtterance = null;
  if (activeAudioEl) {
    try {
      activeAudioEl.pause();
      activeAudioEl.currentTime = 0;
    } catch {}
    activeAudioEl = null;
  }
  if (activeAudioUrl) {
    try {
      URL.revokeObjectURL(activeAudioUrl);
    } catch {}
    activeAudioUrl = null;
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      if (hadUtterance || window.speechSynthesis.speaking || window.speechSynthesis.pending) {
        window.speechSynthesis.cancel();
      }
    } catch {}
  }
}

/**
 * Speaks a message aloud automatically choosing a Telugu (te-IN), Hindi (hi-IN), or English (en-IN/en-US) voice.
 */
export function speakBilingualText(text: string, callbacks?: SpeakCallbacks): boolean {
  if (!isSpeechSynthesisSupported()) {
    callbacks?.onEnd?.();
    return false;
  }

  const cleanText = stripSpeechMarkdown(text);
  if (!cleanText) {
    callbacks?.onEnd?.();
    return false;
  }

  try {
    const needsCancel = window.speechSynthesis.speaking || window.speechSynthesis.pending;
    if (needsCancel) {
      window.speechSynthesis.cancel();
    }
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
    }
    clearSpeechWatchdog();
    const lang = detectMessageLanguage(cleanText);
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.lang = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : 'en-IN';
    utterance.rate = lang === 'en' ? 0.98 : 0.96;
    utterance.pitch = 1.04;

    const voices = window.speechSynthesis.getVoices();
    if (lang === 'te') {
      const teVoice =
        voices.find((v) => v.lang.toLowerCase().startsWith('te') && (v.name.includes('Natural') || v.name.includes('Google') || v.name.includes('Shruti'))) ||
        voices.find((v) => v.lang.toLowerCase().startsWith('te'));
      if (teVoice) {
        utterance.voice = teVoice;
      }
    } else if (lang === 'hi') {
      const hiVoice =
        voices.find((v) => v.lang.toLowerCase().startsWith('hi') && (v.name.includes('Natural') || v.name.includes('Swara') || v.name.includes('Google'))) ||
        voices.find((v) => v.lang.toLowerCase().startsWith('hi'));
      if (hiVoice) {
        utterance.voice = hiVoice;
      }
    } else {
      const enVoice =
        voices.find(
          (v) =>
            v.lang.toLowerCase().startsWith('en-in') &&
            (v.name.includes('Neerja') || v.name.includes('Natural') || v.name.includes('Google'))
        ) ||
        voices.find(
          (v) =>
            v.lang.toLowerCase().startsWith('en') &&
            (v.name.includes('Natural') ||
              v.name.includes('Aria') ||
              v.name.includes('Jenny') ||
              v.name.includes('Ava') ||
              v.name.includes('Google UK English Female') ||
              v.name.includes('Google US English') ||
              v.name.includes('Samantha') ||
              v.name.includes('Zira'))
        ) ||
        voices.find((v) => v.lang.toLowerCase().startsWith('en'));
      if (enVoice) {
        utterance.voice = enVoice;
      }
    }

    const speakSession = activeSpeakSessionId;
    let finished = false;
    let started = false;
    let startWatchdog: number | null = null;
    const clearLocalTimers = () => {
      clearSpeechWatchdog();
      if (startWatchdog !== null && typeof window !== 'undefined') {
        window.clearTimeout(startWatchdog);
        startWatchdog = null;
      }
    };
    const finishOnce = (isError: boolean, err?: any) => {
      if (finished) return;
      finished = true;
      clearLocalTimers();
      if (activeUtterance === utterance) {
        activeUtterance = null;
      }
      if (isError) {
        callbacks?.onError?.(err);
      } else {
        callbacks?.onEnd?.();
      }
    };

    utterance.onstart = () => {
      started = true;
      if (startWatchdog !== null && typeof window !== 'undefined') {
        window.clearTimeout(startWatchdog);
        startWatchdog = null;
      }
      callbacks?.onStart?.();
    };
    utterance.onend = () => finishOnce(false);
    utterance.onerror = (e) => finishOnce(true, e);

    // Prevent Chrome GC from dropping utterance callbacks + watchdog if browser blocks autoplay or freezes speaking
    activeUtterance = utterance;
    startWatchdog = window.setTimeout(() => {
      if (!finished && !started) {
        try {
          window.speechSynthesis.cancel();
        } catch {}
        finishOnce(false);
      }
    }, 2400);
    const estimatedMs = Math.max(6000, Math.min(26000, cleanText.length * 130));
    activeSpeechWatchdog = window.setTimeout(() => {
      if (!finished) {
        try {
          window.speechSynthesis.cancel();
        } catch {}
        finishOnce(false);
      }
    }, estimatedMs);

    const triggerSpeak = () => {
      if (finished || speakSession !== activeSpeakSessionId) return;
      try {
        if (window.speechSynthesis.paused) {
          window.speechSynthesis.resume();
        }
        window.speechSynthesis.speak(utterance);
      } catch (err) {
        finishOnce(true, err);
      }
    };

    // Chrome frequently drops utterances if speak() is called in the exact same tick as cancel()
    if (needsCancel) {
      window.setTimeout(triggerSpeak, 60);
    } else {
      triggerSpeak();
    }
    return true;
  } catch (err) {
    callbacks?.onError?.(err);
    return false;
  }
}

/**
 * Plays response using backend Gemini TTS / Sarvam Bulbul v3 / Piper TTS when configured,
 * transparently falling back immediately to browser SpeechSynthesis when no backend TTS is configured.
 */
export async function speakWithBackendVoiceOrFallback(
  text: string,
  callbacks?: SpeakCallbacks
): Promise<boolean> {
  const cleanText = stripSpeechMarkdown(text);
  if (!cleanText) {
    callbacks?.onEnd?.();
    return false;
  }

  stopAllSpeech();
  const sessionId = ++activeSpeakSessionId;
  const lang = detectMessageLanguage(cleanText);
  const targetLang = lang === 'te' ? 'te-IN' : lang === 'hi' ? 'hi-IN' : 'en-IN';

  const backendTtsReady = await isBackendTtsAvailable();
  if (sessionId !== activeSpeakSessionId) {
    return false;
  }

  if (backendTtsReady) {
    try {
      const { blob, engine } = await auraService.synthesizeSpeechWithEngine(cleanText, targetLang);
      if (sessionId !== activeSpeakSessionId) {
        return false;
      }
      const isBackendAudio =
        Boolean(engine) &&
        engine !== 'fallback_chime' &&
        blob &&
        blob.size > 256;

      if (isBackendAudio) {
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        activeAudioEl = audio;
        activeAudioUrl = url;

        let settled = false;
        const cleanupAudio = () => {
          clearSpeechWatchdog();
          if (activeAudioUrl === url) {
            URL.revokeObjectURL(url);
            activeAudioUrl = null;
          }
          if (activeAudioEl === audio) activeAudioEl = null;
        };
        const finishAudio = () => {
          if (settled) return;
          settled = true;
          cleanupAudio();
          callbacks?.onEnd?.();
        };

        audio.onplay = () => callbacks?.onStart?.();
        audio.onended = () => finishAudio();
        audio.onerror = () => {
          if (settled) return;
          settled = true;
          cleanupAudio();
          speakBilingualText(cleanText, callbacks);
        };

        const estimatedMs = Math.max(9000, Math.min(35000, cleanText.length * 160));
        activeSpeechWatchdog = window.setTimeout(() => {
          if (!settled) {
            try {
              audio.pause();
            } catch {}
            finishAudio();
          }
        }, estimatedMs);

        callbacks?.onStart?.();
        try {
          await audio.play();
          return true;
        } catch {
          if (settled) return false;
          settled = true;
          cleanupAudio();
          if (sessionId !== activeSpeakSessionId) return false;
          return speakBilingualText(cleanText, callbacks);
        }
      }
    } catch {
      if (sessionId !== activeSpeakSessionId) return false;
      // Fall back cleanly to browser SpeechSynthesis below
    }
  }

  return speakBilingualText(cleanText, callbacks);
}

export const speakWithPiperOrFallback = speakWithBackendVoiceOrFallback;

export function playReminderChime(): void {
  if (typeof window === 'undefined') return;
  const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
  if (!AudioCtx) return;

  try {
    const ctx: AudioContext = new AudioCtx();
    const notes = [523.25, 659.25, 783.99]; // C5 -> E5 -> G5 calm healthcare chime
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const start = ctx.currentTime + idx * 0.18;
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, start);
      gain.gain.setValueAtTime(0.001, start);
      gain.gain.exponentialRampToValueAtTime(0.16, start + 0.04);
      gain.gain.exponentialRampToValueAtTime(0.001, start + 0.45);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(start);
      osc.stop(start + 0.46);
    });
    window.setTimeout(() => {
      try {
        ctx.close();
      } catch {}
    }, 1400);
  } catch {
    // Ignore Web Audio restriction errors
  }
}

export function playWakeAckChime(): void {
  if (typeof window === 'undefined') return;
  const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
  if (!AudioCtx) return;

  try {
    const ctx: AudioContext = new AudioCtx();
    const notes = [587.33, 880]; // D5 -> A5 crisp wake acknowledgment
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      const start = ctx.currentTime + idx * 0.09;
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, start);
      gain.gain.setValueAtTime(0.001, start);
      gain.gain.exponentialRampToValueAtTime(0.14, start + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, start + 0.22);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(start);
      osc.stop(start + 0.24);
    });
    window.setTimeout(() => {
      try {
        ctx.close();
      } catch {}
    }, 650);
  } catch {
    // Ignore Web Audio restriction errors
  }
}

export function showBrowserMedicationNotification(
  medicineName: string,
  dosage: string,
  scheduledTime: string
): void {
  if (typeof window === 'undefined' || !('Notification' in window)) return;
  if (Notification.permission !== 'granted') return;
  try {
    new Notification(`Time to Take Your Medicine: ${medicineName}`, {
      body: `Scheduled for ${scheduledTime} (${dosage}). Open Senior Sathi to confirm.`,
      tag: `med-reminder-${medicineName}-${scheduledTime}`,
    });
  } catch {
    // Ignore environments restricting Notification constructor
  }
}

export interface VoiceRecorderOptions {
  silenceTimeoutMs?: number;
  noSpeechTimeoutMs?: number;
  maxDurationMs?: number;
  continuous?: boolean;
  language?: AuraLanguagePreference;
  initialDelayMs?: number;
}

export interface VoiceRecorderHandlers {
  onListeningChange: (listening: boolean) => void;
  onTranscribingChange: (transcribing: boolean) => void;
  onInterimTranscript?: (text: string) => void;
  onTranscript: (text: string, detectedLanguage?: AuraLanguage) => void;
  onNoSpeech?: () => void;
  onError: (title: string, message: string, type?: 'error' | 'warning') => void;
}

let activeVoiceGuard = false;

const VOICE_TAB_ID = `tab_${Math.random().toString(36).slice(2, 10)}_${Date.now()}`;
const crossTabReleaseListeners = new Set<() => void>();
let voiceMutexChannel: BroadcastChannel | null = null;

function ensureVoiceMutexChannel(): void {
  if (typeof window === 'undefined' || voiceMutexChannel) return;
  try {
    if ('BroadcastChannel' in window) {
      voiceMutexChannel = new BroadcastChannel('senior-sathi-voice-mutex');
      voiceMutexChannel.onmessage = (ev: MessageEvent) => {
        if (ev?.data?.type === 'claim' && ev?.data?.tabId !== VOICE_TAB_ID) {
          crossTabReleaseListeners.forEach((cb) => {
            try {
              cb();
            } catch {}
          });
        }
      };
    }
  } catch {
    voiceMutexChannel = null;
  }
}

function broadcastVoiceClaim(): void {
  ensureVoiceMutexChannel();
  try {
    voiceMutexChannel?.postMessage({ type: 'claim', tabId: VOICE_TAB_ID, ts: Date.now() });
  } catch {}
}

export class BilingualVoiceController {
  private mediaRecorder: MediaRecorder | null = null;
  private mediaStream: MediaStream | null = null;
  private audioContext: AudioContext | null = null;
  private vadTimer: number | null = null;
  private speechCommitTimer: number | null = null;
  private speechRecycleTimer: number | null = null;
  private startDelayTimer: number | null = null;
  private recognition: any = null;
  private chunks: BlobPart[] = [];
  private aborted = false;
  private manualStop = false;
  private hadSpeech = false;
  private vadActive = false;
  private consecutiveFastEnds = 0;
  private startSessionId = 0;
  private listeningEmitted = false;
  private fallbackLangOverride: string | null = null;

  constructor() {
    ensureVoiceMutexChannel();
    crossTabReleaseListeners.add(() => {
      if (this.recognition || this.mediaRecorder) {
        this.abort();
      }
    });
  }

  private cleanupSpeechTimers() {
    if (this.speechCommitTimer !== null) {
      window.clearTimeout(this.speechCommitTimer);
      this.speechCommitTimer = null;
    }
    if (this.speechRecycleTimer !== null) {
      window.clearTimeout(this.speechRecycleTimer);
      this.speechRecycleTimer = null;
    }
    if (this.startDelayTimer !== null) {
      window.clearTimeout(this.startDelayTimer);
      this.startDelayTimer = null;
    }
  }

  private cleanupVad() {
    if (this.vadTimer !== null) {
      window.clearInterval(this.vadTimer);
      this.vadTimer = null;
    }
    if (this.audioContext) {
      try {
        this.audioContext.close();
      } catch {}
      this.audioContext = null;
    }
  }

  private cleanupStream() {
    this.cleanupVad();
    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach((track) => {
        try {
          track.stop();
        } catch {}
      });
      this.mediaStream = null;
    }
  }

  /**
   * Monitors mic RMS volume and automatically stops recording once the user speaks
   * and then pauses for the configured silence timeout (default ~1.8 seconds).
   */
  private startSilenceMonitor(stream: MediaStream, options?: VoiceRecorderOptions) {
    if (typeof window === 'undefined') return;
    const AudioCtx =
      window.AudioContext || (window as any).webkitAudioContext;
    if (!AudioCtx) return;

    const silenceTimeoutMs = Math.max(800, Math.min(5000, options?.silenceTimeoutMs ?? 1800));
    const noSpeechTimeoutMs = Math.max(4000, options?.noSpeechTimeoutMs ?? 10000);
    const maxDurationMs = Math.max(10000, options?.maxDurationMs ?? 45000);

    try {
      const ctx: AudioContext = new AudioCtx();
      const source = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 1024;
      source.connect(analyser);

      const buffer = new Float32Array(analyser.fftSize);
      const startedAt = Date.now();
      let firstSpeechAt = 0;
      let lastSpeechAt = startedAt;
      let speechFrames = 0;
      let noiseSum = 0;
      let noiseCount = 0;
      let noiseFloor = 0.008;

      this.vadActive = true;
      this.hadSpeech = false;
      this.audioContext = ctx;
      this.vadTimer = window.setInterval(() => {
        if (!this.mediaRecorder || this.mediaRecorder.state !== 'recording') {
          this.cleanupVad();
          return;
        }

        if (typeof analyser.getFloatTimeDomainData === 'function') {
          analyser.getFloatTimeDomainData(buffer);
        } else {
          const byteBuf = new Uint8Array(analyser.fftSize);
          analyser.getByteTimeDomainData(byteBuf);
          for (let i = 0; i < byteBuf.length; i++) {
            buffer[i] = (byteBuf[i] - 128) / 128;
          }
        }

        let sqSum = 0;
        for (let i = 0; i < buffer.length; i++) {
          sqSum += buffer[i] * buffer[i];
        }
        const rms = Math.sqrt(sqSum / buffer.length);
        const now = Date.now();

        if (now - startedAt <= 450 && rms < 0.04) {
          noiseSum += rms;
          noiseCount += 1;
          noiseFloor = Math.min(0.03, Math.max(0.004, noiseSum / noiseCount));
        }

        const speechThreshold = Math.max(0.008, noiseFloor * 1.8);
        if (rms >= speechThreshold) {
          speechFrames += 1;
          if (speechFrames >= 2) {
            if (!this.hadSpeech) firstSpeechAt = now;
            this.hadSpeech = true;
            lastSpeechAt = now;
          }
        } else if (this.hadSpeech && now - firstSpeechAt >= 450 && now - lastSpeechAt >= silenceTimeoutMs) {
          this.stopInternal(false);
        } else if (!this.hadSpeech && now - startedAt >= noSpeechTimeoutMs) {
          this.stopInternal(false);
        } else if (now - startedAt >= maxDurationMs) {
          this.stopInternal(false);
        }
      }, 100);
    } catch {
      this.vadActive = false;
      // Manual stop/Done button remains available if Web Audio monitoring fails
    }
  }

  start(handlers: VoiceRecorderHandlers, options?: VoiceRecorderOptions): void {
    this.abort();
    const sessionId = ++this.startSessionId;
    this.aborted = false;
    this.manualStop = false;
    this.hadSpeech = false;
    this.vadActive = false;
    this.listeningEmitted = false;
    this.fallbackLangOverride = null;
    this.consecutiveFastEnds = 0;
    activeVoiceGuard = true;
    broadcastVoiceClaim();

    const hasBrowserSpeechRec =
      typeof window !== 'undefined' &&
      Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);

    // Fast synchronous path: when backend STT is not configured, start SpeechRecognition
    // directly inside the user click gesture (no async fetch / getUserMedia mic-handle contention).
    if (cachedBackendSttAvailable === false && hasBrowserSpeechRec) {
      const delayMs = Math.max(0, options?.initialDelayMs ?? 0);
      if (delayMs > 0 && typeof window !== 'undefined') {
        this.startDelayTimer = window.setTimeout(() => {
          this.startDelayTimer = null;
          if (!this.aborted && sessionId === this.startSessionId) {
            this.startSpeechRecognitionFallback(handlers, options, sessionId);
          }
        }, delayMs);
      } else {
        this.startSpeechRecognitionFallback(handlers, options, sessionId);
      }
      return;
    }

    void this.startAsyncWithBackendCheck(handlers, options, sessionId, hasBrowserSpeechRec);
  }

  private async startAsyncWithBackendCheck(
    handlers: VoiceRecorderHandlers,
    options: VoiceRecorderOptions | undefined,
    sessionId: number,
    hasBrowserSpeechRec: boolean
  ): Promise<void> {
    const backendSttReady = await isBackendSttAvailable();
    if (this.aborted || sessionId !== this.startSessionId) return;

    // If neither browser SpeechRecognition (e.g. Firefox) nor server-side STT is available,
    // fail immediately with a clear notice instead of recording into a 503 loop.
    if (!backendSttReady && !hasBrowserSpeechRec) {
      activeVoiceGuard = false;
      handlers.onListeningChange(false);
      handlers.onError(
        'Voice Input Unsupported in This Browser',
        'Live voice recognition is not built into Firefox. Please open Senior Sathi in Google Chrome or Microsoft Edge for hands-free "Hey Siri" and voice replies, or type / tap a quick prompt below.',
        'warning'
      );
      return;
    }

    const canUseMediaRecorder =
      backendSttReady &&
      typeof navigator !== 'undefined' &&
      Boolean(navigator.mediaDevices?.getUserMedia) &&
      typeof MediaRecorder !== 'undefined';

    if (canUseMediaRecorder) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });
        if (this.aborted || sessionId !== this.startSessionId) {
          stream.getTracks().forEach((t) => {
            try {
              t.stop();
            } catch {}
          });
          return;
        }
        this.mediaStream = stream;
        this.chunks = [];

        const candidates = [
          'audio/webm;codecs=opus',
          'audio/webm',
          'audio/ogg;codecs=opus',
          'audio/mp4',
        ];
        const mimeType = candidates.find((m) => {
          try {
            return MediaRecorder.isTypeSupported(m);
          } catch {
            return false;
          }
        });

        const recorder = mimeType
          ? new MediaRecorder(stream, { mimeType })
          : new MediaRecorder(stream);

        recorder.ondataavailable = (ev) => {
          if (ev.data && ev.data.size > 0) {
            this.chunks.push(ev.data);
          }
        };

        recorder.onstop = async () => {
          const capturedType = recorder.mimeType || mimeType || 'audio/webm';
          const collected = [...this.chunks];
          this.chunks = [];
          this.mediaRecorder = null;
          this.cleanupStream();
          handlers.onListeningChange(false);

          if (this.aborted || collected.length === 0) {
            return;
          }

          if (this.vadActive && !this.hadSpeech && !this.manualStop) {
            if (options?.continuous) {
              handlers.onNoSpeech?.();
              return;
            }
            handlers.onError(
              'No Speech Detected',
              'I did not hear anyone speaking. Tap the microphone and speak clearly when ready.',
              'warning'
            );
            return;
          }

          const blob = new Blob(collected, { type: capturedType });
          if (blob.size < 256) {
            if (options?.continuous) {
              handlers.onNoSpeech?.();
              return;
            }
            handlers.onError(
              'No Speech Captured',
              'No audio was captured. Please speak clearly before tapping Done.',
              'warning'
            );
            return;
          }

          handlers.onTranscribingChange(true);
          try {
            const res = await auraService.transcribeVoice(blob, options?.language || 'auto');
            const text = (res?.text || '').trim();
            const detected: AuraLanguage =
              res?.language === 'te'
                ? 'te'
                : res?.language === 'hi'
                ? 'hi'
                : detectMessageLanguage(text);
            if (text) {
              handlers.onTranscript(text, detected);
            } else if (options?.continuous) {
              handlers.onNoSpeech?.();
            } else {
              handlers.onError(
                'Speech Not Recognized',
                'Could not hear clear speech in English, Telugu, or Hindi. Please try speaking again.',
                'warning'
              );
            }
          } catch (err: any) {
            const status = err?.response?.status;
            const detail = err?.response?.data?.detail || err?.response?.data?.error;
            if (status === 503 && hasBrowserSpeechRec) {
              cachedBackendSttAvailable = false;
              handlers.onTranscribingChange(false);
              this.startSpeechRecognitionFallback(handlers, options);
              return;
            }
            handlers.onError(
              status === 503 ? 'Voice Transcription Unavailable' : 'Voice Transcription Failed',
              detail || 'Could not transcribe voice automatically. Please type or try again.',
              status === 503 ? 'warning' : 'error'
            );
          } finally {
            handlers.onTranscribingChange(false);
          }
        };

        recorder.onerror = () => {
          this.cleanupStream();
          this.mediaRecorder = null;
          handlers.onListeningChange(false);
          handlers.onError('Microphone Error', 'Microphone recording stopped unexpectedly.', 'error');
        };

        this.mediaRecorder = recorder;
        recorder.start(250);
        this.startSilenceMonitor(stream, options);
        handlers.onListeningChange(true);
        return;
      } catch (err: any) {
        this.cleanupStream();
        if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
          handlers.onError(
            'Microphone Permission Denied',
            'Please allow microphone access in your browser to speak in English, Telugu, or Hindi.',
            'error'
          );
          return;
        }
        // Fall through to Web Speech API fallback if getUserMedia/MediaRecorder failed to start
      }
    }

    const delayMs = Math.max(0, options?.initialDelayMs ?? 0);
    if (delayMs > 0 && typeof window !== 'undefined') {
      this.startDelayTimer = window.setTimeout(() => {
        this.startDelayTimer = null;
        if (!this.aborted && sessionId === this.startSessionId) {
          this.startSpeechRecognitionFallback(handlers, options, sessionId);
        }
      }, delayMs);
    } else {
      this.startSpeechRecognitionFallback(handlers, options, sessionId);
    }
  }

  private startSpeechRecognitionFallback(
    handlers: VoiceRecorderHandlers,
    options?: VoiceRecorderOptions,
    sessionId: number = this.startSessionId
  ) {
    if (typeof window === 'undefined' || this.aborted || sessionId !== this.startSessionId) return;
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      activeVoiceGuard = false;
      this.listeningEmitted = false;
      handlers.onListeningChange(false);
      handlers.onError(
        'Voice Input Unavailable',
        'Voice input is not supported in this browser. Please type your query in English, Telugu, or Hindi.',
        'warning'
      );
      return;
    }

    this.cleanupSpeechTimers();

    try {
      const recognition = new SpeechRecognition();
      const language = options?.language;
      const resolvedLang =
        this.fallbackLangOverride !== null
          ? this.fallbackLangOverride
          : language === 'te'
            ? 'te-IN'
            : language === 'hi'
              ? 'hi-IN'
              : 'en-IN';
      if (resolvedLang) {
        recognition.lang = resolvedLang;
      }
      recognition.interimResults = true;
      // Single-utterance mode avoids Chromium's continuous-mode abort bugs and finalizes turns faster
      recognition.continuous = false;
      recognition.maxAlternatives = 1;

      const startedAt = Date.now();
      const commitDelayMs = Math.max(900, Math.min(2400, options?.silenceTimeoutMs ?? 1200));
      let latestTranscript = '';
      let committed = false;
      let hadFatalError = false;
      let lastErrorCode: string | null = null;
      let didStart = false;

      const emitStopped = () => {
        activeVoiceGuard = false;
        this.listeningEmitted = false;
        handlers.onListeningChange(false);
      };

      const commitTranscriptNow = () => {
        if (committed || this.aborted || sessionId !== this.startSessionId) return;
        const text = latestTranscript.trim();
        if (!text) return;
        committed = true;
        this.cleanupSpeechTimers();
        if (this.recognition === recognition) {
          this.recognition = null;
        }
        try {
          recognition.onend = null;
          recognition.onresult = null;
          recognition.onerror = null;
          recognition.onstart = null;
          recognition.stop();
        } catch {}
        emitStopped();
        const explicitLang: AuraLanguage | undefined =
          language === 'te' || language === 'hi' || language === 'en' ? language : undefined;
        const detected = detectMessageLanguage(text);
        handlers.onTranscript(
          text,
          detected !== 'en' ? detected : explicitLang || detected
        );
      };

      recognition.onstart = () => {
        if (this.aborted || sessionId !== this.startSessionId) return;
        didStart = true;
        if (!this.listeningEmitted) {
          this.listeningEmitted = true;
          handlers.onListeningChange(true);
        }
      };

      recognition.onresult = (event: any) => {
        if (this.aborted || committed || sessionId !== this.startSessionId) return;
        this.consecutiveFastEnds = 0;

        let transcript = '';
        let lastResultIsFinal = false;
        for (let i = 0; i < event.results.length; ++i) {
          transcript += event.results[i][0].transcript;
          if (i === event.results.length - 1) {
            lastResultIsFinal = Boolean(event.results[i].isFinal);
          }
        }
        const cleaned = transcript.trim();
        if (cleaned) {
          latestTranscript = cleaned;
          handlers.onInterimTranscript?.(latestTranscript);
          if (this.speechCommitTimer !== null) {
            window.clearTimeout(this.speechCommitTimer);
          }
          // Commit quickly once user finishes speaking so Aura replies like a real human
          const waitMs = lastResultIsFinal ? Math.min(450, commitDelayMs) : Math.min(1150, commitDelayMs);
          this.speechCommitTimer = window.setTimeout(() => {
            commitTranscriptNow();
          }, waitMs);
        }
      };

      recognition.onerror = (event: any) => {
        if (this.aborted || sessionId !== this.startSessionId) return;
        const errCode = event?.error;
        lastErrorCode = errCode || null;
        if (errCode === 'not-allowed' || errCode === 'service-not-allowed') {
          hadFatalError = true;
          this.cleanupSpeechTimers();
          emitStopped();
          handlers.onError(
            'Microphone Permission Denied',
            'Please allow microphone access in your browser to use voice input.',
            'error'
          );
        } else if (errCode === 'audio-capture') {
          hadFatalError = true;
          this.cleanupSpeechTimers();
          emitStopped();
          handlers.onError(
            'No Microphone Detected',
            'No active microphone was found. Please check your device microphone.',
            'error'
          );
        } else if (errCode === 'language-not-supported' && this.fallbackLangOverride === null) {
          this.fallbackLangOverride = 'en-US';
        } else if (errCode === 'network') {
          if (this.fallbackLangOverride === null && resolvedLang === 'en-IN') {
            this.fallbackLangOverride = 'en-US';
            return;
          }
          hadFatalError = true;
          this.cleanupSpeechTimers();
          emitStopped();
          handlers.onError(
            'Voice Service Notice',
            'Browser speech recognition could not reach its cloud service. Please check your internet connection or try Chrome/Edge in a standalone tab.',
            'warning'
          );
        } else if (errCode !== 'no-speech' && errCode !== 'aborted') {
          hadFatalError = true;
          this.cleanupSpeechTimers();
          emitStopped();
          handlers.onError(
            'Voice Input Notice',
            `Recognition issue: ${errCode}. You can still type in English, Telugu, or Hindi.`,
            'warning'
          );
        }
      };

      recognition.onend = () => {
        if (this.recognition === recognition) {
          this.recognition = null;
        }
        if (committed || sessionId !== this.startSessionId) return;
        this.cleanupSpeechTimers();

        if (this.aborted || hadFatalError) {
          emitStopped();
          return;
        }

        if (latestTranscript.trim()) {
          commitTranscriptNow();
          return;
        }

        const elapsed = Date.now() - startedAt;

        // Track rapid exits (<1200ms) and retry once with browser default locale before pausing cleanly
        if (elapsed < 1200 || !didStart) {
          this.consecutiveFastEnds += 1;

          if (this.consecutiveFastEnds === 1) {
            this.fallbackLangOverride = '';
            this.speechRecycleTimer = window.setTimeout(() => {
              if (!this.aborted && sessionId === this.startSessionId) {
                this.startSpeechRecognitionFallback(handlers, options, sessionId);
              }
            }, 520);
            return;
          }

          emitStopped();
          const inIframe = (() => {
            try {
              return window.self !== window.top;
            } catch {
              return true;
            }
          })();
          const reasonHint = lastErrorCode
            ? ` (${lastErrorCode})`
            : !didStart
              ? ' (microphone audio did not attach)'
              : '';
          const guidance = inIframe
            ? 'Embedded preview frames (or Brave/another open tab) can block browser speech recognition. Click "Open in New Chrome Tab" below so Chrome gives Aura full microphone access, or type below.'
            : 'Make sure you are using Google Chrome or Microsoft Edge (Brave blocks Web Speech API) and no other tab is using the mic, then tap the mic button again.';
          handlers.onError(
            'Microphone Paused',
            `Browser speech recognition closed right away${reasonHint}. ${guidance}`,
            'warning'
          );
          return;
        } else {
          this.consecutiveFastEnds = 0;
        }

        // In continuous mode, silently keep listening after normal browser idle timeouts without blinking UI
        if (options?.continuous) {
          this.speechRecycleTimer = window.setTimeout(() => {
            if (!this.aborted && sessionId === this.startSessionId) {
              this.startSpeechRecognitionFallback(handlers, options, sessionId);
            }
          }, 420);
          return;
        }

        emitStopped();
      };

      this.recognition = recognition;
      recognition.start();
    } catch {
      this.cleanupSpeechTimers();
      activeVoiceGuard = false;
      this.listeningEmitted = false;
      handlers.onListeningChange(false);
      handlers.onError('Microphone Error', 'Could not start voice input.', 'error');
    }
  }

  private stopInternal(isManual: boolean) {
    this.aborted = false;
    this.manualStop = isManual;
    this.cleanupVad();
    this.cleanupSpeechTimers();
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      try {
        this.mediaRecorder.stop();
      } catch {}
      return;
    }
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch {}
    }
  }

  stop() {
    this.stopInternal(true);
  }

  abort() {
    this.aborted = true;
    this.startSessionId += 1;
    activeVoiceGuard = false;
    this.listeningEmitted = false;
    this.cleanupSpeechTimers();
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      try {
        this.mediaRecorder.stop();
      } catch {}
    }
    this.mediaRecorder = null;
    this.cleanupStream();
    if (this.recognition) {
      const ref = this.recognition;
      this.recognition = null;
      try {
        ref.onend = null;
        ref.onresult = null;
        ref.onerror = null;
        ref.onstart = null;
        ref.abort();
      } catch {}
    }
  }
}

export interface WakeMatchResult {
  matched: boolean;
  phrase: string;
  trailingCommand: string;
}

const DEFAULT_WAKE_ALIASES = [
  'hey siri',
  'hi siri',
  'hello siri',
  'ok siri',
  'okay siri',
  'hey siree',
  'hey seery',
  'hey seri',
  'siri',
  'హే సిరి',
  'హాయ్ సిరి',
  'హలో సిరి',
  'సిరి',
  'हे सिरी',
  'हाय सिरी',
  'हेलो सिरी',
  'सिरी',
];

const SINGLE_WORD_WAKE_ALIASES = new Set(['siri', 'సిరి', 'सिरी']);
const WAKE_GREETING_WORDS = new Set([
  'hey',
  'hi',
  'hii',
  'hello',
  'helo',
  'hay',
  'he',
  'ok',
  'okay',
  'a',
  'ay',
  'ey',
  'o',
  'oh',
  'hye',
  'హే',
  'హాయ్',
  'హలో',
  'हे',
  'हाय',
  'हेलो',
]);
const WAKE_TARGET_STEMS = ['siri'];

function levenshteinDistance(a: string, b: string): number {
  const m = a.length;
  const n = b.length;
  if (m === 0) return n;
  if (n === 0) return m;
  const prev = new Array<number>(n + 1);
  const curr = new Array<number>(n + 1);
  for (let j = 0; j <= n; j++) prev[j] = j;
  for (let i = 1; i <= m; i++) {
    curr[0] = i;
    for (let j = 1; j <= n; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      curr[j] = Math.min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost);
    }
    for (let j = 0; j <= n; j++) prev[j] = curr[j];
  }
  return prev[n];
}

function isFuzzySiriWord(word: string): boolean {
  if (!word || word.length < 3 || word.length > 6) return false;
  return WAKE_TARGET_STEMS.some((stem) => levenshteinDistance(word, stem) <= 1);
}

export function matchWakePhrase(
  transcript: string,
  preferredPhrase: string = 'Hey Siri'
): WakeMatchResult {
  const normalized = transcript
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, ' ')
    .replace(/\s+/g, ' ')
    .trim();

  if (!normalized) {
    return { matched: false, phrase: '', trailingCommand: '' };
  }

  const normalizedPreferred = preferredPhrase
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, ' ')
    .replace(/\s+/g, ' ')
    .trim();

  const phrases = Array.from(
    new Set([normalizedPreferred, ...DEFAULT_WAKE_ALIASES].filter(Boolean))
  ).sort((a, b) => b.length - a.length);

  for (const phrase of phrases) {
    const escaped = phrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const regex = new RegExp(`(?:^|\\s)${escaped}(?:\\s+(.*))?$`, 'i');
    const match = normalized.match(regex);
    if (match) {
      if (SINGLE_WORD_WAKE_ALIASES.has(phrase) && normalized.split(' ').length > 3 && !normalized.startsWith(`${phrase} `)) {
        continue;
      }
      return {
        matched: true,
        phrase,
        trailingCommand: (match[1] || '').trim(),
      };
    }
  }

  // Phonetic fallback for common speech-recognition variants of "Siri".
  const words = normalized.split(' ').filter(Boolean);
  for (let i = 0; i < words.length - 1; i++) {
    if (WAKE_GREETING_WORDS.has(words[i]) && isFuzzySiriWord(words[i + 1])) {
      return {
        matched: true,
        phrase: `${words[i]} ${words[i + 1]}`,
        trailingCommand: words.slice(i + 2).join(' ').trim(),
      };
    }
  }

  return { matched: false, phrase: '', trailingCommand: '' };
}

export interface WakeWordControllerHandlers {
  onStatusChange: (status: 'idle' | 'listening' | 'paused' | 'denied' | 'unsupported' | 'error', detail?: string) => void;
  onWakeDetected: (trailingCommand: string) => void;
  onHeardText?: (transcript: string) => void;
}

/**
 * Continuous lightweight wake-word listener using browser-local SpeechRecognition.
 * Never streams continuous microphone audio to Groq backend.
 */
export class WakeWordController {
  private recognition: any = null;
  private enabled = false;
  private paused = false;
  private preferredPhrase = 'Hey Siri';
  private handlers: WakeWordControllerHandlers | null = null;
  private restartTimer: number | null = null;
  private watchdogTimer: number | null = null;
  private lastTriggerAt = 0;
  private lastActivityAt = 0;
  private networkErrorCount = 0;
  private recognitionLang = 'en-IN';

  constructor() {
    ensureVoiceMutexChannel();
    crossTabReleaseListeners.add(() => {
      if (this.enabled && !this.paused) {
        this.pause('Paused because another tab is using the microphone');
      }
    });
  }

  setPreferredPhrase(phrase: string) {
    this.preferredPhrase = phrase || 'Hey Siri';
  }

  start(handlers: WakeWordControllerHandlers, preferredPhrase: string = 'Hey Siri') {
    this.handlers = handlers;
    this.preferredPhrase = preferredPhrase || 'Hey Siri';

    if (!isWakeWordSupported()) {
      this.enabled = false;
      handlers.onStatusChange(
        'unsupported',
        'Continuous browser wake-word detection is unavailable in this browser. You can use the microphone button directly.'
      );
      return;
    }

    this.enabled = true;
    this.paused = false;
    this.launchRecognition();
  }

  isActive(): boolean {
    return Boolean(this.enabled && !this.paused && this.recognition);
  }

  pause(reason: string = 'Paused while Aura is active'): boolean {
    const wasRunning = Boolean(this.recognition);
    this.paused = true;
    this.clearTimers();
    this.stopRecognitionInstance();
    if (this.enabled) {
      this.handlers?.onStatusChange('paused', reason);
    }
    return wasRunning;
  }

  resume() {
    if (!this.enabled) return;
    this.paused = false;
    this.launchRecognition();
  }

  stop() {
    this.enabled = false;
    this.paused = false;
    this.clearTimers();
    this.stopRecognitionInstance();
    this.handlers?.onStatusChange('idle');
  }

  private clearTimers() {
    if (this.restartTimer !== null) {
      window.clearTimeout(this.restartTimer);
      this.restartTimer = null;
    }
    if (this.watchdogTimer !== null) {
      window.clearInterval(this.watchdogTimer);
      this.watchdogTimer = null;
    }
  }

  private stopRecognitionInstance() {
    if (this.recognition) {
      const ref = this.recognition;
      this.recognition = null;
      try {
        ref.onend = null;
        ref.onresult = null;
        ref.onerror = null;
        ref.onstart = null;
        ref.abort();
      } catch {}
    }
  }

  private scheduleRestart(delayMs: number = 400) {
    if (this.restartTimer !== null) {
      window.clearTimeout(this.restartTimer);
      this.restartTimer = null;
    }
    if (!this.enabled || this.paused) return;
    this.restartTimer = window.setTimeout(() => {
      if (this.enabled && !this.paused) {
        this.launchRecognition();
      }
    }, delayMs);
  }

  private ensureWatchdog() {
    if (this.watchdogTimer !== null || typeof window === 'undefined') return;
    // Periodically recycle if browser SpeechRecognition silently stalls without firing onend
    this.watchdogTimer = window.setInterval(() => {
      if (!this.enabled || this.paused) return;
      if (this.recognition && Date.now() - this.lastActivityAt > 35000) {
        this.stopRecognitionInstance();
        this.scheduleRestart(250);
      }
    }, 10000);
  }

  private launchRecognition() {
    if (!this.enabled || this.paused || this.recognition || activeVoiceGuard) return;
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) return;

    try {
      const rec = new SpeechRecognition();
      rec.continuous = true;
      rec.interimResults = true;
      if (this.recognitionLang) {
        rec.lang = this.recognitionLang;
      }
      rec.maxAlternatives = 5;

      rec.onstart = () => {
        this.networkErrorCount = 0;
        this.lastActivityAt = Date.now();
        this.ensureWatchdog();
        if (this.enabled && !this.paused) {
          this.handlers?.onStatusChange('listening', `Listening locally for "${this.preferredPhrase}"`);
        }
      };

      rec.onsoundstart = () => {
        this.lastActivityAt = Date.now();
      };

      rec.onresult = (event: any) => {
        if (!this.enabled || this.paused) return;
        this.networkErrorCount = 0;
        this.lastActivityAt = Date.now();
        const now = Date.now();
        if (now - this.lastTriggerAt < 2200) return;

        const startIdx = Math.max(0, event.resultIndex - 1);
        let latestDisplayTranscript = '';

        for (let i = startIdx; i < event.results.length; i++) {
          const result = event.results[i];
          if (!result) continue;
          const isFinal = Boolean(result.isFinal);
          const altCount = Math.min(result.length || 1, 5);
          if (result[0]?.transcript) {
            latestDisplayTranscript = String(result[0].transcript).trim();
          }

          for (let alt = 0; alt < altCount; alt++) {
            const transcript = result[alt]?.transcript || '';
            const prevTranscript = i > 0 ? event.results[i - 1]?.[0]?.transcript || '' : '';
            const candidates = prevTranscript ? [transcript, `${prevTranscript} ${transcript}`] : [transcript];

            for (const candidate of candidates) {
              const match = matchWakePhrase(candidate, this.preferredPhrase);
              if (match.matched && isFinal) {
                this.lastTriggerAt = now;
                this.handlers?.onHeardText?.(candidate.trim());
                this.pause('Wake word heard — switching to voice command');
                this.handlers?.onWakeDetected(match.trailingCommand);
                return;
              }
            }
          }
        }

        if (latestDisplayTranscript) {
          this.handlers?.onHeardText?.(latestDisplayTranscript);
        }
      };

      rec.onerror = (event: any) => {
        const errCode = event?.error;
        this.stopRecognitionInstance();
        if (errCode === 'not-allowed' || errCode === 'service-not-allowed') {
          this.enabled = false;
          this.clearTimers();
          this.handlers?.onStatusChange(
            'denied',
            'Microphone permission denied. Enable mic access in browser settings and reload the preview to use "Hey Siri".'
          );
          return;
        }
        if (errCode === 'language-not-supported') {
          this.recognitionLang = this.recognitionLang === 'en-IN' ? 'en-US' : '';
          this.scheduleRestart(300);
          return;
        }
        if (errCode === 'audio-capture') {
          this.handlers?.onStatusChange('error', 'No active microphone device was detected.');
          this.scheduleRestart(2500);
          return;
        }
        if (errCode === 'network') {
          this.networkErrorCount += 1;
          if (this.recognitionLang === 'en-IN' && this.networkErrorCount === 1) {
            this.recognitionLang = 'en-US';
            this.scheduleRestart(600);
            return;
          }
          if (this.networkErrorCount >= 2) {
            this.handlers?.onStatusChange(
              'error',
              'Browser speech recognition service had a network error. Try Chrome/Edge or tap the mic button directly.'
            );
            this.scheduleRestart(4500);
            return;
          }
          this.scheduleRestart(1000);
          return;
        }
        if (errCode === 'no-speech') {
          this.scheduleRestart(450);
          return;
        }
        if (errCode === 'aborted') {
          this.networkErrorCount += 1;
          if (this.networkErrorCount >= 2) {
            this.paused = true;
            this.clearTimers();
            this.handlers?.onStatusChange(
              'paused',
              'Wake-word paused because speech recognition was aborted by the browser or another tab.'
            );
            return;
          }
          this.scheduleRestart(1200);
          return;
        }
        this.handlers?.onStatusChange('error', `Wake-word listener paused (${errCode || 'unknown error'}).`);
        this.scheduleRestart(1500);
      };

      rec.onend = () => {
        this.recognition = null;
        if (this.enabled && !this.paused) {
          this.scheduleRestart(300);
        }
      };

      this.recognition = rec;
      this.lastActivityAt = Date.now();
      rec.start();
    } catch (err: any) {
      this.recognition = null;
      const retryMs = err?.name === 'InvalidStateError' ? 350 : 1200;
      this.scheduleRestart(retryMs);
    }
  }
}

