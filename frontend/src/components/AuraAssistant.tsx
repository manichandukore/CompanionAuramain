import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useLocation } from 'react-router-dom';
import {
  Bot,
  Info,
  Languages,
  Maximize2,
  Mic,
  MicOff,
  Minimize2,
  Pause,
  PhoneOff,
  Play,
  Radio,
  RotateCcw,
  Send,
  SlidersHorizontal,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import type { AuraLanguagePreference } from '../types';
import { useAuraStore } from '../store/auraStore';
import { useAppStore } from '../store';
import { detectMessageLanguage } from '../utils/auraVoice';
import { AuraMessageText } from './aura/AuraMessageText';
import { AuraDraftEditorCard } from './aura/AuraDraftEditorCard';
import {
  AuraCaregiverEmailCard,
  AuraEmergencyBanner,
  hasCaregiverEmailAlert,
  isEmergencyMessage,
} from './aura/AuraEmergencyBanner';

const LANGUAGE_OPTIONS: Array<{ id: AuraLanguagePreference; label: string; nativeLabel: string }> = [
  { id: 'auto', label: 'Auto', nativeLabel: 'Auto' },
  { id: 'en', label: 'English', nativeLabel: 'English' },
  { id: 'te', label: 'Telugu', nativeLabel: 'తెలుగు' },
  { id: 'hi', label: 'Hindi', nativeLabel: 'हिन्दी' },
];

const QUICK_PROMPTS_BY_LANGUAGE: Record<AuraLanguagePreference, string[]> = {
  auto: [
    'Check today’s medicines',
    'ఈరోజు నా మందులు ఏమిటి?',
    'आज की दवाइयाँ दिखाएँ',
    'నాకు తలనొప్పిగా ఉంది',
    'मेरे सिर में दर्द है',
  ],
  en: [
    'Check today’s medicines',
    'Summarize my lab reports',
    'Add headache to body map',
    'My upcoming doctor appointments',
  ],
  te: [
    'ఈరోజు నా మందులు ఏమిటి?',
    'నాకు తలనొప్పిగా ఉంది',
    'నా ల్యాబ్ రిపోర్టులు చెప్పండి',
    'నా డాక్టర్ అపాయింట్‌మెంట్లు',
  ],
  hi: [
    'आज की दवाइयाँ दिखाएँ',
    'मेरे सिर में दर्द है',
    'मेरी लैब रिपोर्ट बताएँ',
    'डॉक्टर की अपॉइंटमेंट दिखाएँ',
  ],
};

const PLACEHOLDER_BY_LANGUAGE: Record<AuraLanguagePreference, string> = {
  auto: 'Speak or type in English, తెలుగు, or हिन्दी...',
  en: 'Speak or type in English (medicines, symptoms, reports)...',
  te: 'తెలుగులో మాట్లాడండి లేదా టైప్ చేయండి (మందులు, లక్షణాలు)...',
  hi: 'हिन्दी में बोलें या टाइप करें (दवाइयाँ, लक्षण, रिपोर्ट)...',
};

/**
 * AuraAssistant — Floating Multilingual Voice Assistant Modal (English, Telugu, Hindi).
 * Anchored via React Portal to document.body with hands-free "Hey Siri" wake-word,
 * continuous voice conversation, automatic language matching, and emergency SOS alerts.
 */
export const AuraAssistant: React.FC = () => {
  const [mounted, setMounted] = useState(false);
  const [showVoiceSettings, setShowVoiceSettings] = useState(false);

  const location = useLocation();
  const { user } = useAppStore();
  const {
    isOpen,
    isFullScreen,
    messages,
    inputText,
    preferredLanguage,
    isTyping,
    isListening,
    isTranscribing,
    isSpeaking,
    speakingMessageId,
    voiceOutputEnabled,
    autoSubmitVoice,
    wakeWordEnabled,
    wakePhrase,
    voiceSilenceTimeoutMs,
    wakeWordStatus,
    wakeWordStatusDetail,
    wakeWordHeardText,
    micPermissionStatus,
    hasWakeWordSupport,
    hasSpeechRecognition,
    hasSpeechSynthesis,
    conversationState,
    isContinuousMode,
    continuousTranscript,
    voiceNotice,
    toggleAura,
    closeAura,
    toggleFullScreen,
    setInputText,
    setPreferredLanguage,
    setVoicePreferences,
    stopWakeWordListener,
    sendMessage,
    confirmDraft,
    cancelDraft,
    startListening,
    stopListening,
    speakMessage,
    stopSpeaking,
    startContinuousConversation,
    pauseContinuousConversation,
    resumeContinuousConversation,
    interruptSpeaking,
    endContinuousConversation,
    toggleVoiceOutput,
    newConsultation,
    clearVoiceNotice,
  } = useAuraStore();

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isTyping, isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const focusTimer = window.setTimeout(() => {
      inputRef.current?.focus();
    }, 140);

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        closeAura();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.clearTimeout(focusTimer);
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [isOpen, closeAura]);

  if (!mounted || typeof document === 'undefined') {
    return null;
  }

  const isOnDedicatedAuraPage = location.pathname === '/aura';
  const showLauncher = !isOnDedicatedAuraPage;
  const showModal = isOpen && (!isOnDedicatedAuraPage || isContinuousMode);
  const quickPrompts = QUICK_PROMPTS_BY_LANGUAGE[preferredLanguage];

  const handleSend = (text?: string) => {
    const payload = (text ?? inputText).trim();
    if (!payload || isTyping) return;
    void sendMessage(payload);
  };

  const handleInputKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleMicPress = () => {
    if (isContinuousMode) {
      if (isSpeaking) {
        interruptSpeaking();
      } else if (conversationState === 'PAUSED') {
        resumeContinuousConversation();
      } else if (isListening || conversationState === 'STARTING') {
        pauseContinuousConversation();
      } else {
        startListening();
      }
      return;
    }

    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  };

  const handleToggleWakeWord = () => {
    void setVoicePreferences({
      wakeWordEnabled: wakeWordStatus !== 'listening',
      voiceOutputEnabled: true,
      autoSubmitVoice: true,
    });
  };

  const portalContent = (
    <>
      {/* ================================================================= */}
      {/* FLOATING LAUNCHER BUTTON & WAKE-WORD CHIP                         */}
      {/* ================================================================= */}
      {showLauncher && (
        <div className="group fixed bottom-6 right-6 z-50 sm:bottom-8 sm:right-8 select-none print:hidden">
          {!isOpen && isContinuousMode && (
            <button
              type="button"
              onClick={toggleAura}
              className="mb-2 ml-auto flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold shadow-lg border border-emerald-300 bg-emerald-600 text-white hover:bg-emerald-700 transition-colors"
            >
              <span className="w-2 h-2 rounded-full bg-white animate-ping inline-block" />
              <span>
                {conversationState === 'LISTENING'
                  ? 'Listening (EN / తెలుగు / हिन्दी)'
                  : conversationState === 'PROCESSING'
                  ? 'Aura Thinking...'
                  : conversationState === 'RESPONDING' || isSpeaking
                  ? 'Aura Speaking...'
                  : conversationState === 'PAUSED'
                  ? 'Voice Paused'
                  : 'Hands-Free Active'}
              </span>
            </button>
          )}

          {!isOpen && !isContinuousMode && !isListening && !isSpeaking && hasWakeWordSupport && (
            <button
              type="button"
              title={
                wakeWordStatusDetail ||
                `Tap once and allow microphone access, then say "${wakePhrase}" while this tab is open`
              }
              onClick={() => {
                if (wakeWordStatus === 'listening') {
                  void startContinuousConversation(
                    preferredLanguage !== 'auto' ? preferredLanguage : undefined
                  );
                } else {
                  void setVoicePreferences({
                    wakeWordEnabled: true,
                    voiceOutputEnabled: true,
                    autoSubmitVoice: true,
                  });
                }
              }}
              className={`mb-2 ml-auto flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[11px] font-bold shadow-md border transition-colors max-w-[240px] ${
                wakeWordStatus === 'listening'
                  ? 'bg-white text-[#006269] border-[#006269]/30 hover:bg-[#F0FDF4]'
                  : wakeWordStatus === 'error' || wakeWordStatus === 'denied'
                  ? 'bg-red-50 text-red-700 border-red-200 hover:bg-red-100'
                  : 'bg-white text-[#285F9C] border-[#285F9C]/30 hover:bg-[#EBF2FA]'
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full shrink-0 ${
                  wakeWordStatus === 'listening'
                    ? 'bg-[#006269] animate-pulse'
                    : wakeWordStatus === 'error' || wakeWordStatus === 'denied'
                    ? 'bg-red-600'
                    : 'bg-[#285F9C]'
                }`}
              />
              <span className="truncate">
                {wakeWordStatus === 'listening'
                  ? wakeWordHeardText
                    ? `Heard: "${wakeWordHeardText}"`
                    : `Listening • Say "${wakePhrase}"`
                  : wakeWordStatus === 'denied'
                  ? `Allow Mic for "${wakePhrase}"`
                  : wakeWordStatus === 'error'
                  ? `Retry "${wakePhrase}"`
                  : `Enable "${wakePhrase}" & allow mic`}
              </span>
            </button>
          )}

          <div
            id="aura-floating-tooltip"
            role="tooltip"
            className={`absolute right-full mr-3 top-1/2 -translate-y-1/2 px-3 py-1.5 rounded-xl bg-white border border-[#DCE4EC] text-[#24364B] font-bold text-xs shadow-md whitespace-nowrap pointer-events-none transition-all duration-200 ${
              isOpen
                ? 'opacity-0 scale-95'
                : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 scale-100'
            }`}
          >
            <div className="flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-[#285F9C]" />
              <span>Aura Voice • EN / తెలుగు / हिन्दी</span>
            </div>
          </div>

          <button
            type="button"
            onClick={toggleAura}
            aria-label={isOpen ? 'Close Aura Voice Assistant' : 'Open Aura Voice Assistant'}
            aria-describedby="aura-floating-tooltip"
            aria-haspopup="dialog"
            aria-expanded={isOpen}
            className={`group relative w-14 h-14 sm:w-16 sm:h-16 rounded-full flex items-center justify-center border-2 border-white shadow-xl transition-all duration-200 focus:outline-none focus-visible:ring-4 focus-visible:ring-[#285F9C]/50 active:scale-95 ${
              isOpen
                ? 'bg-[#24364B] text-white hover:bg-[#1A2837]'
                : isListening
                ? 'bg-red-600 text-white ring-4 ring-red-200'
                : isSpeaking
                ? 'bg-[#006269] text-white ring-4 ring-[#006269]/30'
                : 'bg-[#285F9C] text-white hover:bg-[#1E4B7E] hover:shadow-2xl'
            }`}
          >
            {!isOpen && !isListening && (
              <span className="absolute inset-0 rounded-full bg-[#285F9C]/25 animate-ping pointer-events-none duration-1000" />
            )}

            {isOpen ? (
              <X className="w-6 h-6 transition-transform duration-200 group-hover:rotate-90" />
            ) : (
              <div className="relative flex items-center justify-center">
                <Bot className="w-7 h-7 sm:w-8 sm:h-8" />
                <Sparkles className="w-3.5 h-3.5 absolute -top-1 -right-1 text-yellow-300 animate-pulse" />
              </div>
            )}

            {isListening && (
              <span className="absolute -top-1 -right-1 flex h-4 w-4">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-4 w-4 bg-red-600 border border-white" />
              </span>
            )}

            {isSpeaking && !isListening && (
              <span className="absolute -top-1 -right-1 flex h-4 w-4">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-teal-300 opacity-75" />
                <span className="relative inline-flex rounded-full h-4 w-4 bg-teal-500 border border-white" />
              </span>
            )}
          </button>
        </div>
      )}

      {/* ================================================================= */}
      {/* FLOATING MULTILINGUAL VOICE ASSISTANT MODAL                       */}
      {/* ================================================================= */}
      {showModal && (
        <>
          {isFullScreen && (
            <div
              role="presentation"
              onClick={toggleFullScreen}
              className="fixed inset-0 bg-black/40 backdrop-blur-xs z-40 transition-opacity print:hidden"
            />
          )}

          <section
            role="dialog"
            aria-label="Aura Multilingual Voice Assistant"
            aria-modal="true"
            className={`bg-white border border-[#DCE4EC] shadow-2xl z-50 flex flex-col overflow-hidden transition-all duration-200 print:hidden ${
              isFullScreen
                ? 'fixed inset-2 sm:inset-6 lg:inset-10 rounded-2xl'
                : 'fixed inset-x-2 bottom-2 top-16 sm:top-auto sm:inset-x-auto sm:bottom-24 sm:right-6 sm:w-[430px] sm:h-[620px] max-h-[calc(100vh-100px)] rounded-2xl'
            }`}
          >
            {/* Header */}
            <header className="px-4 py-3 bg-[#F2F6FA] border-b border-[#DCE4EC] flex items-center justify-between shrink-0 select-none">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-9 h-9 rounded-xl bg-[#285F9C] text-white flex items-center justify-center font-bold shadow-xs shrink-0">
                  <Bot className="w-5 h-5" />
                </div>
                <div className="flex flex-col min-w-0">
                  <div className="flex items-center gap-1.5">
                    <span className="font-bold text-sm text-[#24364B] truncate">Aura Voice Assistant</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-white text-[#285F9C] font-semibold border border-[#DCE4EC] shrink-0">
                      3 Languages
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 text-[11px] text-[#526274] truncate">
                    {isListening ? (
                      <span className="text-red-600 font-semibold flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-red-600 animate-ping inline-block" />
                        Listening (EN / తెలుగు / हिन्दी)...
                      </span>
                    ) : isTranscribing ? (
                      <span className="text-[#285F9C] font-semibold flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-[#285F9C] animate-pulse inline-block" />
                        Detecting language &amp; transcribing...
                      </span>
                    ) : isSpeaking ? (
                      <span className="text-[#006269] font-semibold flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-[#006269] animate-pulse inline-block" />
                        Speaking aloud...
                      </span>
                    ) : wakeWordStatus === 'listening' ? (
                      <span className="text-[#006269] font-semibold flex items-center gap-1 truncate">
                        <span className="w-2 h-2 rounded-full bg-[#006269] animate-pulse inline-block shrink-0" />
                        <span className="truncate">
                          {wakeWordHeardText
                            ? `Heard: "${wakeWordHeardText}"`
                            : `Say "${wakePhrase}" • Hands-free ready`}
                        </span>
                      </span>
                    ) : (
                      <span className="flex items-center gap-1">
                        <span className="w-2 h-2 rounded-full bg-[#3B8664] inline-block" />
                        English • తెలుగు • हिन्दी
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-1 shrink-0">
                <button
                  type="button"
                  onClick={() => setShowVoiceSettings((v) => !v)}
                  title="Voice & Wake Word Settings"
                  aria-label="Toggle voice preferences"
                  className={`p-1.5 rounded-lg transition-colors ${
                    showVoiceSettings
                      ? 'text-[#285F9C] bg-white shadow-xs'
                      : 'text-[#526274] hover:bg-white hover:text-[#285F9C]'
                  }`}
                >
                  <SlidersHorizontal className="w-4 h-4" />
                </button>

                <button
                  type="button"
                  onClick={newConsultation}
                  title="New consultation"
                  aria-label="Start new consultation"
                  className="p-1.5 rounded-lg text-[#526274] hover:bg-white hover:text-[#285F9C] transition-colors"
                >
                  <RotateCcw className="w-4 h-4" />
                </button>

                {hasSpeechSynthesis && (
                  <button
                    type="button"
                    onClick={toggleVoiceOutput}
                    title={voiceOutputEnabled ? 'Voice reply ON' : 'Voice reply OFF'}
                    aria-label={voiceOutputEnabled ? 'Mute voice reply' : 'Enable voice reply'}
                    className={`p-1.5 rounded-lg transition-colors ${
                      voiceOutputEnabled
                        ? 'text-[#285F9C] bg-white shadow-xs'
                        : 'text-[#526274] hover:bg-white'
                    }`}
                  >
                    {voiceOutputEnabled ? (
                      <Volume2 className="w-4 h-4" />
                    ) : (
                      <VolumeX className="w-4 h-4 opacity-70" />
                    )}
                  </button>
                )}

                <button
                  type="button"
                  onClick={toggleFullScreen}
                  title={isFullScreen ? 'Compact modal' : 'Expand full screen'}
                  aria-label={isFullScreen ? 'Compact modal' : 'Expand full screen'}
                  className="p-1.5 rounded-lg text-[#526274] hover:bg-white hover:text-[#285F9C] transition-colors"
                >
                  {isFullScreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
                </button>

                <button
                  type="button"
                  onClick={closeAura}
                  title="Close Aura"
                  aria-label="Close Aura modal"
                  className="p-1.5 rounded-lg text-[#526274] hover:bg-white hover:text-red-600 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </header>

            {/* Language Switcher + Clinical Safeguard Strip */}
            <div className="bg-[#EBF2FA] px-3.5 py-2 border-b border-[#DCE4EC] flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#526274] shrink-0">
              <div className="flex items-center gap-1.5 min-w-0 truncate">
                <Info className="w-3.5 h-3.5 text-[#285F9C] shrink-0" />
                <span className="truncate">Clinical companion • Auto-SOS on heart/chest pain</span>
              </div>
              <div
                role="group"
                aria-label="Select voice and response language"
                className="flex items-center gap-1 bg-white/95 p-0.5 rounded-lg border border-[#DCE4EC] shrink-0"
              >
                <Languages className="w-3 h-3 text-[#285F9C] ml-1 mr-0.5 shrink-0" />
                {LANGUAGE_OPTIONS.map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setPreferredLanguage(opt.id)}
                    className={`px-2 py-0.5 rounded-md text-[10px] font-bold transition-colors ${
                      preferredLanguage === opt.id
                        ? 'bg-[#285F9C] text-white shadow-2xs'
                        : 'text-[#526274] hover:text-[#285F9C] hover:bg-[#F2F6FA]'
                    }`}
                  >
                    {opt.nativeLabel}
                  </button>
                ))}
              </div>
            </div>

            {/* Hands-Free Multilingual Voice Control Bar */}
            {isContinuousMode ? (
              <div className="bg-[#F0FDF4] border-b border-[#BBF7D0] px-3.5 py-2.5 flex flex-col gap-2 shrink-0">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    {conversationState === 'LISTENING' ? (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-600 text-white font-bold text-xs shadow-xs">
                        <span className="w-2.5 h-2.5 rounded-full bg-white animate-ping inline-block" />
                        <span>Listening (EN / తెలుగు / हिन्दी)</span>
                      </span>
                    ) : conversationState === 'PROCESSING' ? (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-600 text-white font-bold text-xs shadow-xs">
                        <Bot className="w-3.5 h-3.5 animate-spin" />
                        <span>Aura Thinking...</span>
                      </span>
                    ) : conversationState === 'RESPONDING' || isSpeaking ? (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#006269] text-white font-bold text-xs shadow-xs">
                        <Volume2 className="w-3.5 h-3.5 animate-pulse" />
                        <span>Aura Speaking...</span>
                      </span>
                    ) : conversationState === 'PAUSED' ? (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-slate-600 text-white font-bold text-xs shadow-xs">
                        <Pause className="w-3.5 h-3.5" />
                        <span>Voice Paused</span>
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-500 text-white font-bold text-xs shadow-xs">
                        <Radio className="w-3.5 h-3.5 animate-pulse" />
                        <span>{conversationState === 'STARTING' ? 'Starting Voice...' : conversationState}</span>
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-1.5 shrink-0">
                    {(conversationState === 'RESPONDING' || isSpeaking) && (
                      <button
                        type="button"
                        onClick={interruptSpeaking}
                        className="min-h-[36px] px-2.5 py-1 rounded-lg bg-amber-500 hover:bg-amber-600 text-white font-bold text-xs flex items-center gap-1 shadow-xs transition-colors"
                      >
                        <Square className="w-3 h-3 fill-current" />
                        <span>Interrupt</span>
                      </button>
                    )}

                    {conversationState === 'PAUSED' ? (
                      <button
                        type="button"
                        onClick={resumeContinuousConversation}
                        className="min-h-[36px] px-2.5 py-1 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-xs flex items-center gap-1 shadow-xs transition-colors"
                      >
                        <Play className="w-3.5 h-3.5 fill-current" />
                        <span>Resume</span>
                      </button>
                    ) : (
                      conversationState !== 'RESPONDING' &&
                      !isSpeaking && (
                        <button
                          type="button"
                          onClick={pauseContinuousConversation}
                          className="min-h-[36px] px-2.5 py-1 rounded-lg bg-white hover:bg-slate-100 text-[#24364B] border border-[#BBF7D0] font-semibold text-xs flex items-center gap-1 transition-colors"
                        >
                          <Pause className="w-3.5 h-3.5" />
                          <span>Pause</span>
                        </button>
                      )
                    )}

                    <button
                      type="button"
                      onClick={() => void endContinuousConversation('User ended voice session')}
                      className="min-h-[36px] px-2.5 py-1 rounded-lg bg-red-600 hover:bg-red-700 text-white font-bold text-xs flex items-center gap-1 shadow-xs transition-colors"
                    >
                      <PhoneOff className="w-3.5 h-3.5" />
                      <span>End</span>
                    </button>
                  </div>
                </div>

                {continuousTranscript && (
                  <div className="bg-white/95 border border-emerald-300 rounded-lg px-3 py-1.5 text-xs text-emerald-950 flex items-center gap-2">
                    <Mic className="w-3.5 h-3.5 text-emerald-600 shrink-0 animate-pulse" />
                    <span className="font-bold text-emerald-700">Heard:</span>
                    <span className="italic font-medium truncate">&ldquo;{continuousTranscript}&rdquo;</span>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-[#F8FAFC] border-b border-[#DCE4EC] px-3.5 py-2 flex items-center justify-between gap-2 shrink-0">
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-7 h-7 rounded-lg bg-[#006269] text-white flex items-center justify-center shrink-0">
                    <Radio className="w-3.5 h-3.5" />
                  </div>
                  <div className="flex flex-col min-w-0">
                    <span className="font-bold text-xs text-[#24364B] truncate">
                      Hands-Free Multilingual Voice
                    </span>
                    <span className="text-[11px] text-[#526274] truncate">
                      Speak in English, తెలుగు, or हिन्दी
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  {hasWakeWordSupport && (
                    <button
                      type="button"
                      onClick={handleToggleWakeWord}
                      className={`min-h-[34px] px-2.5 py-1 rounded-xl font-bold text-[11px] flex items-center gap-1 border transition-colors ${
                        wakeWordStatus === 'listening'
                          ? 'bg-teal-50 text-[#006269] border-teal-300 hover:bg-teal-100'
                          : 'bg-white text-[#285F9C] border-[#DCE4EC] hover:bg-[#EBF2FA]'
                      }`}
                    >
                      <span
                        className={`w-2 h-2 rounded-full ${
                          wakeWordStatus === 'listening' ? 'bg-[#006269] animate-pulse' : 'bg-slate-400'
                        }`}
                      />
                      <span>{wakeWordStatus === 'listening' ? `"${wakePhrase}" ON` : `"${wakePhrase}"`}</span>
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() =>
                      void startContinuousConversation(
                        preferredLanguage !== 'auto' ? preferredLanguage : undefined
                      )
                    }
                    className="min-h-[34px] px-3 py-1 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-xs flex items-center gap-1.5 shadow-xs transition-all active:scale-95"
                  >
                    <Mic className="w-3.5 h-3.5" />
                    <span>Start Talk</span>
                  </button>
                </div>
              </div>
            )}

            {/* Collapsible Voice Settings Drawer */}
            {showVoiceSettings && (
              <div className="bg-[#F7FAFC] border-b border-[#DCE4EC] px-4 py-3 text-xs text-[#24364B] space-y-2 shrink-0">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold">Voice &amp; Wake Word Preferences</span>
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white border border-[#DCE4EC] text-[#526274]">
                    Mic: {micPermissionStatus}
                  </span>
                </div>

                <div className="grid grid-cols-1 gap-1.5">
                  <label className="flex items-center justify-between gap-2 bg-white px-2.5 py-1.5 rounded-lg border border-[#DCE4EC] cursor-pointer">
                    <span className="font-semibold">Wake Word (&ldquo;{wakePhrase}&rdquo;)</span>
                    <input
                      type="checkbox"
                      checked={wakeWordEnabled && wakeWordStatus === 'listening'}
                      disabled={!hasWakeWordSupport}
                      onChange={(e) => void setVoicePreferences({ wakeWordEnabled: e.target.checked })}
                      className="w-4 h-4 accent-[#006269]"
                    />
                  </label>

                  <label className="flex items-center justify-between gap-2 bg-white px-2.5 py-1.5 rounded-lg border border-[#DCE4EC] cursor-pointer">
                    <span className="font-semibold">Auto-Submit Speech After Pause</span>
                    <input
                      type="checkbox"
                      checked={autoSubmitVoice}
                      onChange={(e) => void setVoicePreferences({ autoSubmitVoice: e.target.checked })}
                      className="w-4 h-4 accent-[#006269]"
                    />
                  </label>

                  <label className="flex items-center justify-between gap-2 bg-white px-2.5 py-1.5 rounded-lg border border-[#DCE4EC] cursor-pointer">
                    <span className="font-semibold">Auto Voice Reply (EN / తెలుగు / हिन्दी)</span>
                    <input
                      type="checkbox"
                      checked={voiceOutputEnabled}
                      onChange={(e) => void setVoicePreferences({ voiceOutputEnabled: e.target.checked })}
                      className="w-4 h-4 accent-[#006269]"
                    />
                  </label>

                  <div className="flex items-center justify-between gap-2 bg-white px-2.5 py-1.5 rounded-lg border border-[#DCE4EC]">
                    <span className="font-semibold text-[#526274]">Silence Delay</span>
                    <select
                      value={voiceSilenceTimeoutMs}
                      onChange={(e) =>
                        void setVoicePreferences({ voiceSilenceTimeoutMs: Number(e.target.value) })
                      }
                      className="bg-[#F2F6FA] border border-[#DCE4EC] rounded px-2 py-0.5 font-semibold text-[#24364B]"
                    >
                      <option value={1200}>1.2s (Quick)</option>
                      <option value={1800}>1.8s (Balanced)</option>
                      <option value={2500}>2.5s (Relaxed)</option>
                    </select>
                  </div>
                </div>

                {wakeWordStatusDetail && (
                  <p className="text-[11px] text-[#526274] leading-snug">
                    Status: <strong className="capitalize text-[#24364B]">{wakeWordStatus}</strong> —{' '}
                    {wakeWordStatusDetail}
                  </p>
                )}

                {wakeWordStatus === 'listening' && (
                  <button
                    type="button"
                    onClick={stopWakeWordListener}
                    className="w-full py-1.5 rounded-lg bg-red-50 border border-red-200 text-red-700 font-bold hover:bg-red-100 transition-colors"
                  >
                    Pause &ldquo;{wakePhrase}&rdquo; Listener
                  </button>
                )}
              </div>
            )}

            {/* Message Stream */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3.5 bg-[#FAFBFD]">
              {messages.map((msg) => {
                const isUser = msg.sender === 'user';
                const isSpeakingThis = isSpeaking && speakingMessageId === msg.id;
                const isEmergencyAlert = isEmergencyMessage(msg);
                const msgLang = detectMessageLanguage(msg.content);

                return (
                  <div
                    key={msg.id}
                    className={`flex flex-col ${isUser ? 'items-end' : 'items-start'} max-w-[90%] ${
                      isUser ? 'ml-auto' : 'mr-auto'
                    }`}
                  >
                    <div className="flex items-center gap-2 px-1 mb-1 text-[11px] text-[#526274]">
                      <span className="font-semibold text-[#24364B]">
                        {isUser ? user.name.split(' ')[0] : 'Aura'}
                      </span>
                      <span>{msg.timestamp}</span>

                      {!isUser && hasSpeechSynthesis && (
                        <button
                          type="button"
                          onClick={() => {
                            if (isSpeakingThis) {
                              if (isContinuousMode) {
                                interruptSpeaking();
                              } else {
                                stopSpeaking();
                              }
                            } else {
                              speakMessage(msg.id, msg.content);
                            }
                          }}
                          title={isSpeakingThis ? 'Stop speaking' : 'Read aloud (EN / తెలుగు / हिन्दी)'}
                          aria-label={isSpeakingThis ? 'Stop speaking' : 'Read message aloud'}
                          className={`p-1 rounded-md transition-colors ${
                            isSpeakingThis
                              ? 'text-[#006269] bg-teal-50 animate-pulse'
                              : 'text-[#526274] hover:text-[#285F9C] hover:bg-slate-100'
                          }`}
                        >
                          {isSpeakingThis ? (
                            <Square className="w-3 h-3 fill-current" />
                          ) : (
                            <Volume2 className="w-3 h-3" />
                          )}
                        </button>
                      )}
                    </div>

                    <div
                      className={`p-3.5 rounded-2xl text-sm leading-relaxed shadow-xs ${
                        isUser
                          ? 'bg-[#285F9C] text-white rounded-tr-none'
                          : isEmergencyAlert
                          ? 'bg-[#FFF5F5] text-[#24364B] border-2 border-[#A83B3B] rounded-tl-none'
                          : 'bg-white text-[#24364B] border border-[#DCE4EC] rounded-tl-none'
                      }`}
                    >
                      <AuraMessageText content={msg.content} isUser={isUser} />

                      {isEmergencyAlert && <AuraEmergencyBanner message={msg} language={msgLang} />}
                      {!isEmergencyAlert && hasCaregiverEmailAlert(msg) && (
                        <AuraCaregiverEmailCard message={msg} language={msgLang} />
                      )}

                      {msg.structuredDraft && (
                        <AuraDraftEditorCard
                          messageId={msg.id}
                          draft={msg.structuredDraft}
                          language={msgLang}
                          compact
                          onConfirm={confirmDraft}
                          onDiscard={cancelDraft}
                        />
                      )}
                    </div>
                  </div>
                );
              })}

              {isTyping && (
                <div className="flex items-center gap-2.5 p-3 rounded-2xl bg-white border border-[#DCE4EC] text-xs text-[#526274] max-w-[82%] shadow-xs">
                  <Bot className="w-4 h-4 text-[#285F9C] animate-bounce" />
                  <span>Aura is preparing your health response...</span>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Multilingual Quick Prompts */}
            <div className="px-3 py-2 bg-white border-t border-[#DCE4EC] flex items-center gap-2 overflow-x-auto text-xs shrink-0 select-none">
              {quickPrompts.map((prompt, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleSend(prompt)}
                  className="h-8 px-3 rounded-full bg-[#F2F6FA] hover:bg-[#E2ECF7] text-[#24364B] border border-[#DCE4EC] whitespace-nowrap transition-colors flex items-center gap-1 shrink-0 font-medium active:scale-95"
                >
                  <Sparkles className="w-3 h-3 text-[#285F9C]" />
                  <span>{prompt}</span>
                </button>
              ))}
            </div>

            {/* Live Speaking / Listening / Transcribing Strips */}
            {isSpeaking && (
              <div className="bg-[#EBF2FA] px-3.5 py-2 border-t border-[#DCE4EC] flex items-center justify-between text-xs text-[#285F9C] shrink-0">
                <div className="flex items-center gap-2">
                  <Volume2 className="w-4 h-4 animate-pulse" />
                  <span className="font-semibold">
                    {isContinuousMode ? 'Aura is speaking... (tap to interrupt)' : 'Aura is speaking...'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={isContinuousMode ? interruptSpeaking : stopSpeaking}
                  className="min-h-[32px] px-3 rounded-lg bg-white hover:bg-red-50 text-red-600 border border-red-200 font-bold text-xs flex items-center gap-1.5"
                >
                  <Square className="w-3 h-3 fill-current" />
                  <span>{isContinuousMode ? 'Interrupt' : 'Stop'}</span>
                </button>
              </div>
            )}

            {isListening && (
              <div className="bg-red-50 px-3.5 py-2 border-t border-red-200 flex items-center justify-between gap-2 text-xs text-red-700 shrink-0">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="w-2.5 h-2.5 rounded-full bg-red-600 animate-ping shrink-0" />
                  <Mic className="w-4 h-4 text-red-600 shrink-0" />
                  <span className="font-semibold truncate">
                    {continuousTranscript
                      ? `Hearing: "${continuousTranscript}"`
                      : preferredLanguage === 'te'
                        ? 'తెలుగులో వింటున్నాను — మాట్లాడండి...'
                        : preferredLanguage === 'hi'
                          ? 'हिन्दी में सुन रही हूँ — बोलिए...'
                          : 'Listening in English, తెలుగు, or हिन्दी — speak now...'}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={isContinuousMode ? pauseContinuousConversation : stopListening}
                  className="min-h-[32px] px-3 rounded-lg bg-white hover:bg-slate-100 text-red-700 border border-red-300 font-bold text-xs shrink-0"
                >
                  {isContinuousMode ? 'Pause' : 'Done'}
                </button>
              </div>
            )}

            {isTranscribing && !isListening && (
              <div className="bg-[#EBF2FA] px-3.5 py-2 border-t border-[#DCE4EC] flex items-center gap-2 text-xs text-[#285F9C] font-semibold shrink-0">
                <Bot className="w-4 h-4 animate-spin" />
                <span>Detecting English / తెలుగు / हिन्दी speech...</span>
              </div>
            )}

            {voiceNotice && !isListening && (
              <div className="bg-amber-50 px-3.5 py-2.5 border-t border-amber-200 flex items-start justify-between gap-2 text-xs text-amber-900 shrink-0">
                <div className="flex items-start gap-2 min-w-0">
                  <Info className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
                  <div className="space-y-1.5 min-w-0">
                    <span className="leading-snug font-medium block">{voiceNotice}</span>
                    {typeof window !== 'undefined' &&
                      (() => {
                        try {
                          return window.self !== window.top;
                        } catch {
                          return true;
                        }
                      })() && (
                        <a
                          href={window.location.href}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-amber-700 hover:bg-amber-800 text-white font-bold text-[11px] transition-colors"
                        >
                          Open in New Chrome Tab
                        </a>
                      )}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={clearVoiceNotice}
                  aria-label="Dismiss voice notice"
                  className="p-0.5 rounded hover:bg-amber-100 text-amber-800 shrink-0"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            )}

            {/* Voice + Text Composer */}
            <footer className="p-3 bg-white border-t border-[#DCE4EC] shrink-0">
              <div className="flex items-center gap-2">
                {hasSpeechRecognition && (
                  <button
                    type="button"
                    onClick={handleMicPress}
                    disabled={isTranscribing}
                    title={
                      isListening
                        ? 'Stop listening'
                        : 'Speak in English, తెలుగు, or हिन्दी'
                    }
                    aria-label={
                      isListening
                        ? 'Stop voice input'
                        : 'Start voice input in English, Telugu, or Hindi'
                    }
                    className={`min-h-[44px] min-w-[44px] rounded-xl flex items-center justify-center transition-all shadow-xs shrink-0 active:scale-95 disabled:opacity-50 ${
                      isListening
                        ? 'bg-red-600 text-white ring-4 ring-red-200'
                        : isContinuousMode && conversationState === 'PAUSED'
                        ? 'bg-amber-100 text-amber-800 border border-amber-300'
                        : 'bg-[#F2F6FA] hover:bg-[#E2ECF7] text-[#526274] hover:text-[#285F9C] border border-[#DCE4EC]'
                    }`}
                  >
                    {isListening ? (
                      <MicOff className="w-5 h-5" />
                    ) : isContinuousMode && conversationState === 'PAUSED' ? (
                      <Play className="w-5 h-5" />
                    ) : (
                      <Mic className="w-5 h-5" />
                    )}
                  </button>
                )}

                <input
                  ref={inputRef}
                  type="text"
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  onKeyDown={handleInputKeyDown}
                  placeholder={PLACEHOLDER_BY_LANGUAGE[preferredLanguage]}
                  aria-label="Ask Aura in English, Telugu, or Hindi"
                  className="flex-1 min-h-[44px] px-3.5 bg-[#FAFBFD] border border-[#DCE4EC] rounded-xl text-sm text-[#24364B] placeholder:text-[#526274]/70 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#285F9C]/40 focus:border-[#285F9C] transition-all"
                />

                <button
                  type="button"
                  onClick={() => handleSend()}
                  disabled={!inputText.trim() || isTyping}
                  title="Send message"
                  aria-label="Send message to Aura"
                  className="min-h-[44px] px-4 rounded-xl bg-[#285F9C] hover:bg-[#1E4B7E] disabled:opacity-40 text-white font-bold text-xs flex items-center gap-1.5 transition-colors shadow-xs shrink-0 active:scale-95"
                >
                  <span className="hidden sm:inline">Send</span>
                  <Send className="w-4 h-4" />
                </button>
              </div>
            </footer>
          </section>
        </>
      )}
    </>
  );

  return createPortal(portalContent, document.body);
};

export default AuraAssistant;
