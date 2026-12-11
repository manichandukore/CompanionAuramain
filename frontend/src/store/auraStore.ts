import { create } from 'zustand';
import {
  AuraLanguage,
  AuraLanguagePreference,
  ChatConversation,
  ChatMessage,
  ConversationState,
} from '../types';
import { auraService } from '../services/aura.service';
import { auraBridge } from '../services/auraBridge.service';
import { useAppStore } from './index';
import {
  BilingualVoiceController,
  MicPermissionState,
  WakeWordController,
  detectMessageLanguage,
  getMicrophonePermissionStatus,
  isEmergencyPhrase,
  isExplicitEndConversationPhrase,
  isSpeechSynthesisSupported,
  isVoiceInputSupported,
  isWakeWordSupported,
  playWakeAckChime,
  speakWithPiperOrFallback,
  stopAllSpeech,
  unlockBrowserSpeech,
} from '../utils/auraVoice';

const voiceController = new BilingualVoiceController();
const wakeWordController = new WakeWordController();
let wakeResumeTimer: number | null = null;
let wakeHeardClearTimer: number | null = null;
let lastVoiceSubmitAt = 0;

export type WakeWordRuntimeStatus = 'idle' | 'listening' | 'paused' | 'denied' | 'unsupported' | 'error';

export interface AuraStoreState {
  isOpen: boolean;
  isFullScreen: boolean;
  conversations: ChatConversation[];
  activeConversationId: string;
  messages: ChatMessage[];
  inputText: string;
  preferredLanguage: AuraLanguagePreference;
  pendingVoiceLanguage: AuraLanguage | null;
  isTyping: boolean;
  isListening: boolean;
  isTranscribing: boolean;
  isSpeaking: boolean;
  speakingMessageId: string | null;
  voiceOutputEnabled: boolean;
  autoSubmitVoice: boolean;
  wakeWordEnabled: boolean;
  wakePhrase: string;
  voiceSilenceTimeoutMs: number;
  wakeWordStatus: WakeWordRuntimeStatus;
  wakeWordStatusDetail: string;
  wakeWordHeardText: string;
  micPermissionStatus: MicPermissionState;
  hasWakeWordSupport: boolean;
  error: string | null;
  voiceNotice: string | null;
  hasSpeechRecognition: boolean;
  hasSpeechSynthesis: boolean;

  // Continuous Conversation Machine
  conversationState: ConversationState;
  isContinuousMode: boolean;
  continuousTranscript: string;

  // Actions
  openAura: (initialText?: string) => void;
  closeAura: () => void;
  toggleAura: () => void;
  setFullScreen: (full: boolean) => void;
  toggleFullScreen: () => void;
  setInputText: (text: string) => void;
  setPreferredLanguage: (language: AuraLanguagePreference) => void;
  initAura: () => Promise<void>;
  startContinuousConversation: (language?: AuraLanguage) => Promise<void>;
  pauseContinuousConversation: () => void;
  resumeContinuousConversation: () => void;
  interruptSpeaking: () => void;
  endContinuousConversation: (reason?: string) => Promise<void>;
  syncVoicePreferences: () => Promise<void>;
  refreshMicPermission: () => Promise<MicPermissionState>;
  setVoicePreferences: (prefs: {
    wakeWordEnabled?: boolean;
    wakePhrase?: string;
    voiceOutputEnabled?: boolean;
    autoSubmitVoice?: boolean;
    voiceSilenceTimeoutMs?: number;
  }) => Promise<void>;
  startWakeWordListener: () => void;
  stopWakeWordListener: () => void;
  sendMessage: (textToSend?: string, overrideLang?: AuraLanguage) => Promise<void>;
  askAuraNextMedicine: () => Promise<void>;
  confirmDraft: (
    messageId: string,
    actionId?: string,
    draftType?: string,
    updates?: Record<string, any>
  ) => Promise<void>;
  cancelDraft: (messageId: string, actionId?: string) => Promise<void>;
  startListening: () => void;
  stopListening: () => void;
  speakMessage: (messageId: string, text: string) => void;
  stopSpeaking: () => void;
  toggleVoiceOutput: () => void;
  newConsultation: () => void;
  clearError: () => void;
  clearVoiceNotice: () => void;
}

function cancelWakeResumeTimer() {
  if (wakeResumeTimer !== null && typeof window !== 'undefined') {
    window.clearTimeout(wakeResumeTimer);
    wakeResumeTimer = null;
  }
}

function scheduleWakeResumeIfEnabled(get: () => AuraStoreState, delayMs: number = 700) {
  cancelWakeResumeTimer();
  const initial = get();
  if (!initial.wakeWordEnabled || initial.isContinuousMode || typeof window === 'undefined') return;
  wakeResumeTimer = window.setTimeout(() => {
    const state = get();
    if (
      state.wakeWordEnabled &&
      !state.isContinuousMode &&
      !state.isListening &&
      !state.isTranscribing &&
      !state.isSpeaking &&
      !state.isTyping
    ) {
      wakeWordController.resume();
    }
  }, delayMs);
}

function isExplicitDraftConfirmation(text: string): boolean {
  const normalized = text
    .toLowerCase()
    .replace(/[.,!?]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  const englishConfirmation =
    /^(?:(?:yes|yeah|okay|ok|sure)\s+)?(?:please\s+)?(?:confirm(?:\s+(?:it|this|and save))?|save\s+(?:it|this))(?:\s+please)?$/;
  const teluguConfirmation =
    /^(?:(?:అవును|సరే)\s+)?(?:దయచేసి\s+)?(?:సేవ్\s+చేయండి|సేవ్\s+చేయి|నిర్ధారించండి|కన్ఫర్మ్\s+చేయండి|కన్ఫర్మ్\s+చేయి)(?:\s+దయచేసి)?$/;
  const romanizedTeluguConfirmation =
    /^(?:(?:avunu|sare)\s+)?(?:please\s+)?(?:save\s+cheyyandi|save\s+cheyyi|confirm\s+cheyyandi|confirm\s+cheyyi)(?:\s+please)?$/;
  return (
    englishConfirmation.test(normalized) ||
    teluguConfirmation.test(normalized) ||
    romanizedTeluguConfirmation.test(normalized)
  );
}

function getDraftConfirmationReply(draftType: string, saved: boolean, language: AuraLanguage): string {
  if (draftType === 'symptom') {
    if (language === 'te') {
      return saved
        ? 'సరే, మీ లక్షణాన్ని బాడీ మ్యాప్‌లో సేవ్ చేశాను.'
        : 'క్షమించండి, ఆ లక్షణాన్ని సేవ్ చేయలేకపోయాను.';
    }
    if (language === 'hi') {
      return saved
        ? 'ठीक है, मैंने उस लक्षण को आपके बॉडी मैप में सेव कर दिया है।'
        : 'माफ़ कीजिए, उस लक्षण को सेव नहीं किया जा सका।';
    }
    return saved
      ? 'Done, I saved that symptom to your Body Map.'
      : "Sorry, I couldn't save that symptom.";
  }

  if (language === 'te') {
    return saved
      ? 'సరే, ఆ వివరాలను సేవ్ చేశాను.'
      : 'క్షమించండి, ఆ వివరాలను సేవ్ చేయలేకపోయాను.';
  }
  if (language === 'hi') {
    return saved
      ? 'ठीक है, मैंने वे विवरण सेव कर दिए हैं।'
      : 'माफ़ कीजिए, उन विवरणों को सेव नहीं किया जा सका।';
  }
  return saved ? 'Done, I saved those details.' : "Sorry, I couldn't save those details.";
}

export const useAuraStore = create<AuraStoreState>((set, get) => ({
  isOpen: false,
  isFullScreen: false,
  conversations: [],
  activeConversationId: 'conv_today',
  messages: [],
  inputText: '',
  preferredLanguage: 'auto',
  pendingVoiceLanguage: null,
  isTyping: false,
  isListening: false,
  isTranscribing: false,
  isSpeaking: false,
  speakingMessageId: null,
  voiceOutputEnabled: true,
  autoSubmitVoice: true,
  wakeWordEnabled: false,
  wakePhrase: 'Hey Siri',
  voiceSilenceTimeoutMs: 1200,
  wakeWordStatus: isWakeWordSupported() ? 'idle' : 'unsupported',
  wakeWordStatusDetail: isWakeWordSupported()
    ? 'Tap once to enable "Hey Siri" and allow microphone access'
    : 'Continuous browser wake-word detection is not supported in this browser.',
  wakeWordHeardText: '',
  micPermissionStatus: 'prompt',
  hasWakeWordSupport: isWakeWordSupported(),
  error: null,
  voiceNotice: null,
  hasSpeechRecognition: isVoiceInputSupported(),
  hasSpeechSynthesis: isSpeechSynthesisSupported(),

  // Continuous Conversation Machine
  conversationState: 'IDLE',
  isContinuousMode: false,
  continuousTranscript: '',

  openAura: (initialText?: string) => {
    unlockBrowserSpeech();
    get().stopSpeaking();
    set({ isOpen: true, error: null });
    if (initialText !== undefined) {
      set({ inputText: initialText });
    }
    if (get().conversations.length === 0) {
      void get().initAura();
    }
  },

  refreshMicPermission: async () => {
    const perm = await getMicrophonePermissionStatus();
    set({ micPermissionStatus: perm });
    return perm;
  },

  syncVoicePreferences: async () => {
    const prefs = useAppStore.getState().user?.preferences;
    const perm = await getMicrophonePermissionStatus();
    if (!prefs) {
      set({ micPermissionStatus: perm });
      return;
    }

    const nextWakeEnabled = prefs.wakeWordEnabled ?? false;
    const nextPhrase = prefs.wakePhrase || 'Hey Siri';
    set({
      voiceOutputEnabled: prefs.autoVoiceResponse ?? true,
      autoSubmitVoice: prefs.autoSubmitVoice ?? true,
      wakeWordEnabled: nextWakeEnabled,
      wakePhrase: nextPhrase,
      voiceSilenceTimeoutMs: prefs.voiceSilenceTimeoutMs ?? 1800,
      micPermissionStatus: perm,
    });

    wakeWordController.setPreferredPhrase(nextPhrase);
    const state = get();
    if (nextWakeEnabled && perm !== 'denied') {
      if (
        state.wakeWordStatus !== 'listening' &&
        !state.isContinuousMode &&
        !state.isListening &&
        !state.isTranscribing &&
        !state.isSpeaking &&
        !state.isTyping
      ) {
        get().startWakeWordListener();
      }
    } else if (!nextWakeEnabled) {
      get().stopWakeWordListener();
    } else if (perm === 'denied' && state.wakeWordStatus !== 'listening') {
      get().stopWakeWordListener();
    }
  },

  setVoicePreferences: async (prefs) => {
    if (prefs.wakeWordEnabled === true || prefs.voiceOutputEnabled === true) {
      unlockBrowserSpeech();
    }

    const patchPayload: Record<string, any> = {};
    if (prefs.wakeWordEnabled !== undefined) {
      patchPayload.wakeWordEnabled = prefs.wakeWordEnabled;
      set({ wakeWordEnabled: prefs.wakeWordEnabled });
    }
    if (prefs.wakePhrase !== undefined) {
      patchPayload.wakePhrase = prefs.wakePhrase;
      set({ wakePhrase: prefs.wakePhrase });
      wakeWordController.setPreferredPhrase(prefs.wakePhrase);
    }
    if (prefs.voiceOutputEnabled !== undefined) {
      patchPayload.autoVoiceResponse = prefs.voiceOutputEnabled;
      set({ voiceOutputEnabled: prefs.voiceOutputEnabled });
      if (!prefs.voiceOutputEnabled) get().stopSpeaking();
    }
    if (prefs.autoSubmitVoice !== undefined) {
      patchPayload.autoSubmitVoice = prefs.autoSubmitVoice;
      set({ autoSubmitVoice: prefs.autoSubmitVoice });
    }
    if (prefs.voiceSilenceTimeoutMs !== undefined) {
      patchPayload.voiceSilenceTimeoutMs = prefs.voiceSilenceTimeoutMs;
      set({ voiceSilenceTimeoutMs: prefs.voiceSilenceTimeoutMs });
    }

    if (prefs.wakeWordEnabled === true) {
      // Request mic permission cleanly when user explicitly enables wake word
      try {
        if (navigator.mediaDevices?.getUserMedia) {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          stream.getTracks().forEach((t) => t.stop());
          // Yield briefly so OS/browser releases the mic handle before SpeechRecognition attaches
          await new Promise((resolve) => window.setTimeout(resolve, 120));
        }
      } catch (err: any) {
        const errName = err?.name || '';
        const perm = await getMicrophonePermissionStatus();
        const isNotFound = errName === 'NotFoundError' || errName === 'DevicesNotFoundError';
        const isBusy = errName === 'NotReadableError' || errName === 'TrackStartError';

        const title = isNotFound
          ? 'No Microphone Detected'
          : isBusy
            ? 'Microphone Currently In Use'
            : 'Microphone Permission Required';
        const message = isNotFound
          ? 'No microphone device was found. Please connect a microphone and try again.'
          : isBusy
            ? 'Another app or tab is currently using your microphone. Close it and try again.'
            : 'Please allow microphone access in your browser (or reload the preview frame if permission was just updated) to use "Hey Siri".';

        set({
          micPermissionStatus: isNotFound || isBusy ? perm : 'denied',
          wakeWordEnabled: false,
          wakeWordStatus: isNotFound || isBusy ? 'error' : 'denied',
          wakeWordStatusDetail: message,
        });
        useAppStore.getState().addToast({
          type: 'error',
          title,
          message,
        });
        return;
      }
      await get().refreshMicPermission();
      get().startWakeWordListener();
    } else if (prefs.wakeWordEnabled === false) {
      get().stopWakeWordListener();
    }

    try {
      await useAppStore.getState().updateUserPreferences(patchPayload);
    } catch (error) {
      console.error('Unable to save Aura voice preferences:', error);
      useAppStore.getState().addToast({
        type: 'warning',
        title: 'Voice Settings Not Saved',
        message: 'Aura can use these settings now, but could not save them to your profile. Check your connection and try again.',
      });
    }
  },

  startWakeWordListener: () => {
    const current = get();
    if (current.isContinuousMode || current.isListening || current.isSpeaking || current.isTyping) {
      return;
    }
    if (!isWakeWordSupported()) {
      set({
        wakeWordStatus: 'unsupported',
        wakeWordStatusDetail:
          'Continuous browser wake-word detection is not supported in this browser. Use the mic button directly.',
      });
      return;
    }

    wakeWordController.start(
      {
        onStatusChange: (status, detail) => {
          set({
            wakeWordStatus: status,
            wakeWordStatusDetail: detail || '',
            ...(status === 'listening' ? { micPermissionStatus: 'granted' } : {}),
            ...(status === 'denied' ? { wakeWordEnabled: false, micPermissionStatus: 'denied' } : {}),
          });
        },
        onHeardText: (heardText) => {
          set({ wakeWordHeardText: heardText });
          if (wakeHeardClearTimer !== null && typeof window !== 'undefined') {
            window.clearTimeout(wakeHeardClearTimer);
          }
          if (typeof window !== 'undefined') {
            wakeHeardClearTimer = window.setTimeout(() => {
              set({ wakeWordHeardText: '' });
            }, 3000);
          }
        },
        onWakeDetected: (trailingCommand) => {
          playWakeAckChime();
          const cleanedCommand = (trailingCommand || '').trim();
          const pref = get().preferredLanguage;
          set({ voiceOutputEnabled: true, isOpen: true, error: null, wakeWordHeardText: '' });

          if (cleanedCommand && !get().isTyping) {
            const wakeLang = detectMessageLanguage(cleanedCommand);
            set({
              inputText: cleanedCommand,
              pendingVoiceLanguage: wakeLang,
              isContinuousMode: false,
              conversationState: 'IDLE',
            });
            void (async () => {
              if (get().conversations.length === 0) {
                await get().initAura();
              }
              await get().sendMessage(cleanedCommand, wakeLang);
            })();
          } else {
            // Brief yield so wake-word SpeechRecognition releases the mic cleanly, then auto-greet & listen hands-free
            window.setTimeout(() => {
              if (!get().isListening && !get().isTranscribing && !get().isTyping) {
                void get().startContinuousConversation(pref !== 'auto' ? pref : undefined);
              }
            }, 220);
          }
        },
      },
      get().wakePhrase
    );
  },

  stopWakeWordListener: () => {
    if (wakeResumeTimer !== null && typeof window !== 'undefined') {
      window.clearTimeout(wakeResumeTimer);
      wakeResumeTimer = null;
    }
    if (wakeHeardClearTimer !== null && typeof window !== 'undefined') {
      window.clearTimeout(wakeHeardClearTimer);
      wakeHeardClearTimer = null;
    }
    wakeWordController.stop();
    set({
      wakeWordStatus: isWakeWordSupported() ? 'idle' : 'unsupported',
      wakeWordStatusDetail: 'Wake-word listening stopped.',
      wakeWordHeardText: '',
    });
  },

  closeAura: () => {
    voiceController.abort();
    get().stopSpeaking();
    set({
      isOpen: false,
      isFullScreen: false,
      isListening: false,
      isTranscribing: false,
      isContinuousMode: false,
      conversationState: 'IDLE',
    });
    scheduleWakeResumeIfEnabled(get, 650);
  },

  startContinuousConversation: async (language?: AuraLanguage) => {
    unlockBrowserSpeech();
    cancelWakeResumeTimer();
    wakeWordController.pause('Hands-free conversation active');
    stopAllSpeech();
    voiceController.abort();
    set({
      isOpen: true,
      isSpeaking: false,
      speakingMessageId: null,
      isListening: false,
      isContinuousMode: true,
      conversationState: 'STARTING',
      error: null,
    });

    try {
      const targetLang =
        language || (get().preferredLanguage !== 'auto' ? get().preferredLanguage : undefined);
      const session = await auraService.startContinuousConversation(targetLang);
      set((state) => {
        const existingConv = state.conversations.find((c) => c.id === session.sessionId);
        const newConv = existingConv || {
          id: session.sessionId,
          title: session.title,
          lastMessageSnippet: session.initialMessage.content.slice(0, 60) + '...',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
        };
        return {
          activeConversationId: session.sessionId,
          conversations: existingConv ? state.conversations : [newConv, ...state.conversations],
          messages: [...state.messages, session.initialMessage],
          conversationState: 'RESPONDING',
        };
      });

      if (get().voiceOutputEnabled && session.initialMessage.content) {
        await speakWithPiperOrFallback(session.initialMessage.content, {
          onStart: () => {
            set({ isSpeaking: true, speakingMessageId: session.initialMessage.id });
          },
          onEnd: () => {
            set({ isSpeaking: false, speakingMessageId: null });
            window.setTimeout(() => {
              if (
                get().isContinuousMode &&
                get().conversationState !== 'PAUSED' &&
                get().conversationState !== 'ENDED'
              ) {
                set({ conversationState: 'LISTENING' });
                get().startListening();
              }
            }, 420);
          },
          onError: () => {
            set({ isSpeaking: false, speakingMessageId: null });
            window.setTimeout(() => {
              if (
                get().isContinuousMode &&
                get().conversationState !== 'PAUSED' &&
                get().conversationState !== 'ENDED'
              ) {
                set({ conversationState: 'LISTENING' });
                get().startListening();
              }
            }, 420);
          },
        });
      } else {
        set({ conversationState: 'LISTENING' });
        get().startListening();
      }
    } catch (err: any) {
      console.error('Failed to start continuous conversation:', err);
      set({
        isContinuousMode: false,
        isListening: false,
        conversationState: 'ERROR',
        error: 'Failed to start continuous conversation session',
      });
      useAppStore.getState().addToast({
        type: 'error',
        title: 'Conversation Notice',
        message: 'Could not connect continuous conversation. You can still chat or use the microphone button directly.',
      });
    }
  },

  pauseContinuousConversation: () => {
    cancelWakeResumeTimer();
    voiceController.abort();
    stopAllSpeech();
    set({
      conversationState: 'PAUSED',
      isListening: false,
      isSpeaking: false,
      speakingMessageId: null,
    });
  },

  resumeContinuousConversation: () => {
    cancelWakeResumeTimer();
    set({
      conversationState: 'LISTENING',
    });
    get().startListening();
  },

  interruptSpeaking: () => {
    cancelWakeResumeTimer();
    stopAllSpeech();
    set({
      isSpeaking: false,
      speakingMessageId: null,
      conversationState: 'INTERRUPTED',
    });
    window.setTimeout(() => {
      const state = get();
      if (
        state.isContinuousMode &&
        state.conversationState !== 'PAUSED' &&
        state.conversationState !== 'ENDED'
      ) {
        set({ conversationState: 'LISTENING' });
        get().startListening();
      }
    }, 180);
  },

  endContinuousConversation: async (reason?: string) => {
    cancelWakeResumeTimer();
    voiceController.abort();
    stopAllSpeech();
    set({
      conversationState: 'ENDING',
      isListening: false,
      isSpeaking: false,
      speakingMessageId: null,
    });
    const activeId = get().activeConversationId;

    try {
      const pref = get().preferredLanguage;
      const res = await auraService.endContinuousConversation(
        activeId,
        reason,
        pref !== 'auto' ? pref : undefined
      );
      const farewellMsg: ChatMessage = {
        id: `msg_farewell_${Date.now()}`,
        conversationId: activeId,
        sender: 'aura',
        content: res.farewellMessage,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      set((state) => ({
        messages: [...state.messages, farewellMsg],
        conversationState: 'ENDED',
        isContinuousMode: false,
        isListening: false,
      }));

      if (get().voiceOutputEnabled) {
        await speakWithPiperOrFallback(res.farewellMessage, {
          onStart: () => set({ isSpeaking: true, speakingMessageId: farewellMsg.id }),
          onEnd: () => {
            set({ isSpeaking: false, speakingMessageId: null });
            scheduleWakeResumeIfEnabled(get, 850);
          },
          onError: () => {
            set({ isSpeaking: false, speakingMessageId: null });
            scheduleWakeResumeIfEnabled(get, 850);
          },
        });
      } else {
        scheduleWakeResumeIfEnabled(get, 850);
      }
    } catch {
      set({
        conversationState: 'ENDED',
        isContinuousMode: false,
        isListening: false,
        isSpeaking: false,
      });
      scheduleWakeResumeIfEnabled(get, 850);
    }
  },

  toggleAura: () => {
    if (get().isOpen) {
      get().closeAura();
    } else {
      get().openAura();
    }
  },

  setFullScreen: (full: boolean) => set({ isFullScreen: full }),
  toggleFullScreen: () => set((state) => ({ isFullScreen: !state.isFullScreen })),

  setInputText: (text: string) =>
    set({
      inputText: text,
      pendingVoiceLanguage: null,
    }),

  setPreferredLanguage: (language: AuraLanguagePreference) => {
    const wasListening = get().isListening;
    set({ preferredLanguage: language });
    if (wasListening) {
      voiceController.abort();
      window.setTimeout(() => {
        if (!get().isTyping && !get().isSpeaking) {
          get().startListening();
        }
      }, 180);
    }
  },

  initAura: async () => {
    try {
      const convs = await auraService.getConversations();
      if (convs && convs.length > 0) {
        set({ conversations: convs, activeConversationId: convs[0].id });
        const msgs = await auraService.getMessages(convs[0].id);
        set({ messages: msgs });
      } else {
        // Create an initial welcome conversation
        const initialConvId = `conv_${Date.now()}`;
        const user = useAppStore.getState().user;
        const seniorName = user?.name ? user.name.split(' ')[0] : 'elder';
        const welcomeMessage: ChatMessage = {
          id: `msg_welcome_${Date.now()}`,
          conversationId: initialConvId,
          sender: 'aura',
          content: `Namaste ${seniorName} ji! I am Aura, your clinical wellness companion. How can I assist your health today? You can ask about your medication schedules, describe any discomfort for your Body Map, or request an explanation of your lab reports.`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };
        const initialConv: ChatConversation = {
          id: initialConvId,
          title: 'Daily Health Consultation',
          lastMessageSnippet: welcomeMessage.content.slice(0, 60) + '...',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
        };
        set({
          conversations: [initialConv],
          activeConversationId: initialConvId,
          messages: [welcomeMessage],
        });
      }
    } catch (err: any) {
      console.error('Failed to initialize Aura session:', err);
      // Fallback welcome message
      const initialConvId = `conv_${Date.now()}`;
      set({
        conversations: [{
          id: initialConvId,
          title: 'Consultation with Aura',
          lastMessageSnippet: 'Ready for your health inquiries...',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
        }],
        activeConversationId: initialConvId,
        messages: [{
          id: `msg_fallback_${Date.now()}`,
          conversationId: initialConvId,
          sender: 'aura',
          content: 'Namaste! I am Aura, your senior wellness companion. How are you feeling today?',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        }],
      });
    }
  },

  sendMessage: async (textToSend?: string, overrideLang?: AuraLanguage) => {
    const text = (textToSend ?? get().inputText).trim();
    if (!text || get().isTyping) return;

    const pendingDraftMessage = isExplicitDraftConfirmation(text)
      ? [...get().messages]
          .reverse()
          .find(
            (message) =>
              message.sender === 'aura' &&
              message.conversationId === get().activeConversationId &&
              message.structuredDraft?.status === 'pending' &&
              (message.structuredDraft.type === 'symptom' ||
                Boolean(message.structuredDraft.actionId || message.structuredDraft.data?.actionId))
          )
      : undefined;
    if (pendingDraftMessage?.structuredDraft) {
      const draft = pendingDraftMessage.structuredDraft;
      const actionId = draft.actionId || draft.data?.actionId;
      const wasVoiceInput = Boolean(overrideLang || get().pendingVoiceLanguage);
      const preferredLanguage = get().preferredLanguage;
      const shouldResumeContinuous =
        get().isContinuousMode &&
        get().conversationState !== 'PAUSED' &&
        get().conversationState !== 'ENDED';
      const responseLanguage =
        overrideLang ||
        get().pendingVoiceLanguage ||
        (preferredLanguage === 'auto'
          ? detectMessageLanguage(text)
          : preferredLanguage);

      cancelWakeResumeTimer();
      wakeWordController.pause('Confirming the pending health record');
      if (get().isListening) voiceController.abort();
      stopAllSpeech();
      set({
        inputText: '',
        pendingVoiceLanguage: null,
        isListening: false,
        isSpeaking: false,
        speakingMessageId: null,
        isTyping: true,
        conversationState: shouldResumeContinuous ? 'PROCESSING' : get().conversationState,
      });

      await get().confirmDraft(pendingDraftMessage.id, actionId, draft.type);
      const wasSaved =
        get().messages.find((message) => message.id === pendingDraftMessage.id)
          ?.structuredDraft?.status === 'confirmed';
      const confirmationReply = getDraftConfirmationReply(draft.type, wasSaved, responseLanguage);

      set({ isTyping: false });
      const resumeVoice = () => {
        set({ isSpeaking: false, speakingMessageId: null });
        if (shouldResumeContinuous) {
          window.setTimeout(() => {
            if (
              get().isContinuousMode &&
              get().conversationState !== 'PAUSED' &&
              get().conversationState !== 'ENDED'
            ) {
              set({ conversationState: 'LISTENING' });
              get().startListening();
            }
          }, 420);
        } else if (!get().isContinuousMode) {
          scheduleWakeResumeIfEnabled(get);
        }
      };

      if (wasVoiceInput && get().voiceOutputEnabled) {
        const replyId = `voice_confirmation_${Date.now()}`;
        set({
          conversationState: shouldResumeContinuous ? 'RESPONDING' : get().conversationState,
        });
        await speakWithPiperOrFallback(confirmationReply, {
          onStart: () => set({ isSpeaking: true, speakingMessageId: replyId }),
          onEnd: resumeVoice,
          onError: resumeVoice,
        });
      } else {
        resumeVoice();
      }
      return;
    }

    // Interrupt any active voice output or input cleanly without re-scheduling wake word mid-request
    cancelWakeResumeTimer();
    wakeWordController.pause('Processing your request');
    if (get().isListening) {
      voiceController.abort();
    }
    stopAllSpeech();
    set({ isListening: false, isSpeaking: false, speakingMessageId: null });

    const voiceHint = overrideLang ?? (!textToSend ? get().pendingVoiceLanguage : null);
    let pref = get().preferredLanguage;
    if (/\b(speak|talk|reply|respond|chat)\s+(to\s+me\s+)?(in\s+)?telugu\b|\bin\s+telugu\b|\btelugu\s+lo\b|\btelugulo\b|తెలుగులో\s*మాట్లాడ/i.test(text)) {
      pref = 'te';
      set({ preferredLanguage: 'te' });
    } else if (/\b(speak|talk|reply|respond|chat)\s+(to\s+me\s+)?(in\s+)?hindi\b|\bin\s+hindi\b|\bhindi\s+mein\b|हिन्दी\s*में\s*बात/i.test(text)) {
      pref = 'hi';
      set({ preferredLanguage: 'hi' });
    } else if (/\b(speak|talk|reply|respond|chat)\s+(to\s+me\s+)?(in\s+)?english\b|\bin\s+english\b/i.test(text)) {
      pref = 'en';
      set({ preferredLanguage: 'en' });
    }
    const detectedLang = detectMessageLanguage(text);
    const effectiveLang: AuraLanguage | undefined =
      pref !== 'auto'
        ? pref
        : detectedLang !== 'en'
        ? detectedLang
        : voiceHint || undefined;

    const convId = get().activeConversationId || 'conv_today';
    const tempUserMsgId = `temp_user_${Date.now()}`;
    const userMsg: ChatMessage = {
      id: tempUserMsgId,
      conversationId: convId,
      sender: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    // Optimistically append user message and clear input
    set((state) => ({
      messages: [...state.messages, userMsg],
      inputText: '',
      pendingVoiceLanguage: null,
      isTyping: true,
      error: null,
    }));

    try {
      let confirmedUserMsg: ChatMessage | null = null;
      let auraMsg: ChatMessage | null = null;
      let isExplicitEnd = false;

      if (get().isContinuousMode) {
        set({ conversationState: 'PROCESSING' });
        const res = await auraService.sendContinuousMessage(convId, text, effectiveLang);
        confirmedUserMsg = res.userMessage;
        auraMsg = res.auraMessage;
        isExplicitEnd = Boolean(res.isExplicitEnd || res.conversationState === 'ENDED');
      } else {
        const response = await auraService.sendMessage(convId, text, effectiveLang);
        confirmedUserMsg = response.userMsg;
        auraMsg = response.auraMsg;
      }

      // Replace temp user message with server-confirmed message, and append aura message
      set((state) => {
        const filtered = state.messages.filter((m) => m.id !== tempUserMsgId);
        return {
          messages: [...filtered, confirmedUserMsg || userMsg, auraMsg],
          isTyping: false,
        };
      });

      // Update snippet in conversation list
      set((state) => ({
        conversations: state.conversations.map((c) =>
          c.id === convId
            ? { ...c, lastMessageSnippet: auraMsg ? auraMsg.content.slice(0, 60) + '...' : '', updatedAt: new Date().toISOString() }
            : c
        ),
      }));

      // Continuous conversation ending vs speaking flow
      if (isExplicitEnd) {
        set({ conversationState: 'ENDING' });
        if (get().voiceOutputEnabled && auraMsg && auraMsg.content) {
          await speakWithPiperOrFallback(auraMsg.content, {
            onStart: () => set({ isSpeaking: true, speakingMessageId: auraMsg?.id || null }),
            onEnd: () => {
              set({
                isSpeaking: false,
                speakingMessageId: null,
                isContinuousMode: false,
                conversationState: 'ENDED',
                isListening: false,
              });
              scheduleWakeResumeIfEnabled(get, 850);
            },
            onError: () => {
              set({
                isSpeaking: false,
                speakingMessageId: null,
                isContinuousMode: false,
                conversationState: 'ENDED',
                isListening: false,
              });
              scheduleWakeResumeIfEnabled(get, 850);
            },
          });
        } else {
          set({
            isContinuousMode: false,
            conversationState: 'ENDED',
            isListening: false,
          });
          scheduleWakeResumeIfEnabled(get, 850);
        }
      } else if (get().isContinuousMode) {
        set({ conversationState: 'RESPONDING' });
        if (get().voiceOutputEnabled && auraMsg && auraMsg.content) {
          await speakWithPiperOrFallback(auraMsg.content, {
            onStart: () => set({ isSpeaking: true, speakingMessageId: auraMsg?.id || null }),
            onEnd: () => {
              set({ isSpeaking: false, speakingMessageId: null });
              window.setTimeout(() => {
                if (
                  get().isContinuousMode &&
                  get().conversationState !== 'PAUSED' &&
                  get().conversationState !== 'ENDED'
                ) {
                  set({ conversationState: 'LISTENING' });
                  get().startListening();
                }
              }, 420);
            },
            onError: () => {
              set({ isSpeaking: false, speakingMessageId: null });
              window.setTimeout(() => {
                if (
                  get().isContinuousMode &&
                  get().conversationState !== 'PAUSED' &&
                  get().conversationState !== 'ENDED'
                ) {
                  set({ conversationState: 'LISTENING' });
                  get().startListening();
                }
              }, 420);
            },
          });
        } else {
          window.setTimeout(() => {
            if (
              get().isContinuousMode &&
              get().conversationState !== 'PAUSED' &&
              get().conversationState !== 'ENDED'
            ) {
              set({ conversationState: 'LISTENING' });
              get().startListening();
            }
          }, 1200);
        }
      } else {
        // Standard discrete turn voice reply
        if (get().voiceOutputEnabled && auraMsg && auraMsg.content) {
          get().speakMessage(auraMsg.id, auraMsg.content);
        } else {
          scheduleWakeResumeIfEnabled(get);
        }
      }

      // Check attachments for screen navigation, SOS alerts, caregiver pain emails, or form modal directives
      if (auraMsg?.attachments) {
        auraBridge.handleAuraAttachments(auraMsg.attachments);
        const sosAtt = auraMsg.attachments.find((a) => a.type === 'sos');
        if (sosAtt) {
          auraBridge.notifyDataChanged('sos', 'created');
          let contactCount = 0;
          try {
            const parsed = JSON.parse(sosAtt.name);
            contactCount = Array.isArray(parsed?.emailedContacts) ? parsed.emailedContacts.length : 0;
          } catch {}
          useAppStore.getState().addToast({
            type: 'error',
            title: 'Emergency SOS Email Triggered',
            message:
              contactCount > 0
                ? `Automatic SOS alert sent to ${contactCount} emergency contact(s). Please call 112 / 108 immediately.`
                : 'Emergency SOS alert logged. Please call 112 / 108 immediately.',
          });
        }

        const careAtt = auraMsg.attachments.find((a) => a.type === 'caregiver_alert');
        if (careAtt) {
          let recipientNames = 'your son';
          let symptomLabel = 'health update';
          let alertStatus = 'not_sent';
          let alertReason = '';
          try {
            const parsed = JSON.parse(careAtt.name);
            if (Array.isArray(parsed?.emailedContacts) && parsed.emailedContacts.length > 0) {
              recipientNames = parsed.emailedContacts.map((c: any) => c.name).join(', ');
            }
            if (parsed?.symptomName) {
              symptomLabel = String(parsed.symptomName);
            }
            alertStatus =
              parsed?.status ||
              (parsed?.deliveryMode === 'live_brevo' ? 'sent' : '') ||
              parsed?.emailedContacts?.find((c: any) => c.status === 'sent')?.status ||
              'not_sent';
            alertReason = parsed?.reason || '';
          } catch {}
          useAppStore.getState().addToast({
            type: alertStatus === 'sent' ? 'success' : 'warning',
            title: alertStatus === 'sent' ? 'Son Notified' : 'Health Email Not Sent',
            message:
              alertStatus === 'sent'
                ? `A brief ${symptomLabel} alert was emailed to ${recipientNames}.`
                : alertReason === 'caregiver_sync_disabled'
                  ? 'Caregiver sharing is turned off. No health details were emailed.'
                  : alertReason === 'son_email_missing'
                    ? 'No email is saved for your son. Add it under Emergency Contacts to enable alerts.'
                    : alertReason === 'email_service_unconfigured'
                      ? 'The email service is not configured, so no email was sent.'
                      : 'Aura could not confirm delivery. No successful email delivery was reported.',
          });
        }
      }
    } catch (err: any) {
      console.error('Error sending message to Aura:', err);
      const wasContinuous = get().isContinuousMode;
      set({
        isTyping: false,
        conversationState: wasContinuous ? 'PAUSED' : 'IDLE',
      });

      const status = err?.response?.status;
      const detail = err.response?.data?.detail;
      const isLlmUnconfigured =
        typeof detail === 'string' &&
        (detail.includes('LLM_NOT_CONFIGURED') || detail.includes('LLM credentials are not configured'));

      const errorReply: ChatMessage = {
        id: `err_${Date.now()}`,
        conversationId: convId,
        sender: 'aura',
        content:
          status === 401
            ? 'Your session has refreshed. Please sign in again so I can access your health profile and keep helping you.'
            : isLlmUnconfigured
              ? 'Live LLM credentials are not configured in this environment. I am operating with deterministic clinical safety guardrails to assist with your health records.'
              : 'I had a brief trouble connecting right now. Please tap Resume or send your message again.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      set((state) => ({
        messages: [...state.messages, errorReply],
        error: status === 401 ? 'AUTH_EXPIRED' : isLlmUnconfigured ? 'LLM_NOT_CONFIGURED' : 'Network Error',
      }));

      useAppStore.getState().addToast({
        type: isLlmUnconfigured ? 'info' : 'error',
        title: status === 401 ? 'Please Sign In Again' : isLlmUnconfigured ? 'Aura Guidance' : 'Connection Notice',
        message:
          status === 401
            ? 'Your session refreshed. Sign in once to reconnect Aura.'
            : isLlmUnconfigured
              ? 'Operating in deterministic clinical safety mode.'
              : 'Could not reach the assistant service. Please try again.',
      });
    }
  },

  confirmDraft: async (
    messageId: string,
    actionId?: string,
    draftType?: string,
    updates?: Record<string, any>
  ) => {
    try {
      const targetDraft = get().messages.find((m) => m.id === messageId)?.structuredDraft;
      if (actionId) {
        await auraService.confirmAction(actionId, updates);
      } else {
        await auraService.confirmSymptomDraft(messageId, updates);
      }

      set((state) => ({
        messages: state.messages.map((m) =>
          m.id === messageId && m.structuredDraft
            ? {
                ...m,
                structuredDraft: {
                  ...m.structuredDraft,
                  data: updates ? { ...m.structuredDraft.data, ...updates } : m.structuredDraft.data,
                  confirmed: true,
                  status: 'confirmed',
                },
              }
            : m
        ),
      }));

      // Invalidate and refresh application queries across screens
      auraBridge.notifyDataChanged(draftType || targetDraft?.type || 'health_record', 'confirmed');

      useAppStore.getState().addToast({
        type: 'success',
        title: 'Record Saved to Health Portal',
        message: 'Your health record was verified and synchronized successfully.',
      });
    } catch (err: any) {
      console.error('Error confirming draft record:', err);
      useAppStore.getState().addToast({
        type: 'error',
        title: 'Confirmation Failed',
        message: err.response?.data?.detail || 'Could not commit draft record to database.',
      });
    }
  },

  cancelDraft: async (messageId: string, actionId?: string) => {
    try {
      if (actionId) {
        await auraService.cancelAction(actionId);
      }
      set((state) => ({
        messages: state.messages.map((m) =>
          m.id === messageId && m.structuredDraft
            ? {
                ...m,
                structuredDraft: {
                  ...m.structuredDraft,
                  status: 'discarded',
                },
              }
            : m
        ),
      }));

      useAppStore.getState().addToast({
        type: 'info',
        title: 'Draft Cancelled',
        message: 'The proposed record change was discarded.',
      });
    } catch (err: any) {
      console.error('Error cancelling draft:', err);
      // Mark locally as discarded anyway
      set((state) => ({
        messages: state.messages.map((m) =>
          m.id === messageId && m.structuredDraft
            ? {
                ...m,
                structuredDraft: {
                  ...m.structuredDraft,
                  status: 'discarded',
                },
              }
            : m
        ),
      }));
    }
  },

  askAuraNextMedicine: async () => {
    set({ isOpen: true, voiceOutputEnabled: true, error: null });
    if (get().conversations.length === 0) {
      await get().initAura();
    }
    await get().sendMessage('What is my next medicine, and when should I take it?');
  },

  startListening: () => {
    if (!isVoiceInputSupported()) {
      useAppStore.getState().addToast({
        type: 'warning',
        title: 'Speech Recognition Unavailable',
        message: 'Voice input is not supported in this browser. Please type your query in English, Telugu, or Hindi.',
      });
      return;
    }

    unlockBrowserSpeech();
    cancelWakeResumeTimer();
    const wakeWasRunning = wakeWordController.pause('Listening for your voice request');
    const wasSpeaking = get().isSpeaking;
    if (wasSpeaking) {
      stopAllSpeech();
    }
    set({ isSpeaking: false, speakingMessageId: null, continuousTranscript: '', voiceNotice: null });

    const preExistingTypedText = get().isContinuousMode ? '' : get().inputText.trim();

    voiceController.start(
      {
        onListeningChange: (isListening) => {
          set({ isListening });
          if (isListening && get().isContinuousMode) {
            set({ conversationState: 'LISTENING' });
          }
          if (
            !isListening &&
            !get().isContinuousMode &&
            !get().isTranscribing &&
            !get().isTyping &&
            !get().isSpeaking
          ) {
            scheduleWakeResumeIfEnabled(get);
          }
        },
        onTranscribingChange: (isTranscribing) => {
          set({ isTranscribing });
          if (isTranscribing && get().isContinuousMode) {
            set({ conversationState: 'PROCESSING' });
          }
          if (
            !isTranscribing &&
            !get().isContinuousMode &&
            !get().isListening &&
            !get().isTyping &&
            !get().isSpeaking
          ) {
            scheduleWakeResumeIfEnabled(get);
          }
        },
        onInterimTranscript: (interimText) => {
          const display = preExistingTypedText
            ? `${preExistingTypedText} ${interimText}`.trim()
            : interimText;
          set({ inputText: display, continuousTranscript: interimText });
        },
        onTranscript: (transcript, detectedLang) => {
          const resolvedLang = detectedLang || detectMessageLanguage(transcript);
          const cleaned = transcript.trim();
          if (!cleaned) return;
          const combined = preExistingTypedText
            ? `${preExistingTypedText} ${cleaned}`.trim()
            : cleaned;

          set({
            inputText: combined,
            continuousTranscript: cleaned,
            pendingVoiceLanguage: resolvedLang,
          });

          const now = Date.now();
          const isExplicitEnd =
            isExplicitEndConversationPhrase(cleaned) || isExplicitEndConversationPhrase(combined);
          const shouldSubmit =
            get().isContinuousMode ||
            get().autoSubmitVoice ||
            isEmergencyPhrase(cleaned) ||
            isEmergencyPhrase(combined) ||
            isExplicitEnd;

          if (shouldSubmit && !get().isTyping && now - lastVoiceSubmitAt > 800) {
            lastVoiceSubmitAt = now;
            if (get().isContinuousMode) {
              set({ conversationState: isExplicitEnd ? 'ENDING' : 'PROCESSING' });
            }
            void get().sendMessage(combined, resolvedLang);
          }
        },
        onNoSpeech: () => {
          if (
            get().isContinuousMode &&
            get().conversationState === 'LISTENING' &&
            !get().isSpeaking &&
            !get().isTyping
          ) {
            window.setTimeout(() => {
              const state = get();
              if (
                state.isContinuousMode &&
                state.conversationState === 'LISTENING' &&
                !state.isListening &&
                !state.isSpeaking &&
                !state.isTyping
              ) {
                get().startListening();
              }
            }, 850);
          }
        },
        onError: (title, message, type = 'warning') => {
          const lower = title.toLowerCase();
          if (lower.includes('permission denied')) {
            set({
              micPermissionStatus: 'denied',
              conversationState: 'ERROR',
              isContinuousMode: false,
              voiceNotice: message,
            });
          } else if (lower.includes('unsupported') || lower.includes('unavailable')) {
            set({
              isContinuousMode: false,
              isListening: false,
              conversationState: 'IDLE',
              voiceNotice: message,
            });
          } else if (get().isContinuousMode && lower.includes('paused')) {
            set({ conversationState: 'PAUSED', voiceNotice: message });
          } else {
            set({ voiceNotice: message });
          }
          useAppStore.getState().addToast({ type, title, message, duration: 7000 });
          if (!get().isContinuousMode) {
            scheduleWakeResumeIfEnabled(get);
          }
        },
      },
      {
        silenceTimeoutMs: get().voiceSilenceTimeoutMs,
        continuous: get().isContinuousMode,
        language: get().preferredLanguage,
        initialDelayMs: wakeWasRunning ? 320 : wasSpeaking ? 260 : 0,
      }
    );
  },

  stopListening: () => {
    const hasSpokenText = Boolean(get().continuousTranscript.trim() || get().inputText.trim());
    if (hasSpokenText) {
      voiceController.stop();
    } else {
      voiceController.abort();
      set({ isListening: false });
    }
  },

  speakMessage: (messageId: string, text: string) => {
    if (get().isSpeaking && get().speakingMessageId === messageId) {
      get().stopSpeaking();
      return;
    }

    cancelWakeResumeTimer();
    stopAllSpeech();
    set({ isSpeaking: false, speakingMessageId: null });
    wakeWordController.pause('Paused while Aura is speaking');

    void speakWithPiperOrFallback(text, {
      onStart: () => {
        wakeWordController.pause('Paused while Aura is speaking');
        set({ isSpeaking: true, speakingMessageId: messageId });
      },
      onEnd: () => {
        set({ isSpeaking: false, speakingMessageId: null });
        scheduleWakeResumeIfEnabled(get, 750);
      },
      onError: (e) => {
        console.warn('Speech synthesis error:', e);
        set({ isSpeaking: false, speakingMessageId: null });
        scheduleWakeResumeIfEnabled(get, 750);
      },
    });
  },

  stopSpeaking: () => {
    stopAllSpeech();
    set({ isSpeaking: false, speakingMessageId: null });
    scheduleWakeResumeIfEnabled(get, 650);
  },

  toggleVoiceOutput: () => {
    const next = !get().voiceOutputEnabled;
    if (!next) {
      get().stopSpeaking();
    }
    set({ voiceOutputEnabled: next });
    void useAppStore.getState().updateUserPreferences({ autoVoiceResponse: next }).catch(() => {});
  },

  newConsultation: () => {
    const newConvId = `conv_${Date.now()}`;
    const user = useAppStore.getState().user;
    const seniorName = user?.name ? user.name.split(' ')[0] : 'elder';
    const welcomeMessage: ChatMessage = {
      id: `msg_welcome_${Date.now()}`,
      conversationId: newConvId,
      sender: 'aura',
      content: `Good day, ${seniorName} ji! Starting a fresh consultation. How can I help you right now?`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    const newConv: ChatConversation = {
      id: newConvId,
      title: 'New Health Consultation',
      lastMessageSnippet: welcomeMessage.content.slice(0, 60) + '...',
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };
    set((state) => ({
      conversations: [newConv, ...state.conversations],
      activeConversationId: newConvId,
      messages: [welcomeMessage],
      inputText: '',
      error: null,
    }));
  },

  clearError: () => set({ error: null }),
  clearVoiceNotice: () => set({ voiceNotice: null }),
}));

