import React from 'react';
import { useLocation } from 'react-router-dom';
import { Bot, Sparkles, X } from 'lucide-react';
import { useAuraStore } from '../../store/auraStore';

export const AuraFloatingButton: React.FC = () => {
  const location = useLocation();
  const {
    isOpen,
    toggleAura,
    isListening,
    isSpeaking,
    wakeWordEnabled,
    wakeWordStatus,
    wakePhrase,
    hasWakeWordSupport,
    setVoicePreferences,
    isContinuousMode,
    conversationState,
  } = useAuraStore();

  if (location.pathname === '/aura') {
    return null;
  }

  return (
    <div className="group fixed bottom-6 right-6 z-50 sm:bottom-8 sm:right-8 select-none print:hidden">
      {/* Visible Continuous Conversation Chip when minimized */}
      {!isOpen && isContinuousMode && (
        <button
          type="button"
          onClick={toggleAura}
          className="mb-2 ml-auto flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold shadow-lg border border-emerald-300 bg-emerald-600 text-white hover:bg-emerald-700 transition-colors"
        >
          <span className="w-2 h-2 rounded-full bg-white animate-ping inline-block" />
          <span>
            {conversationState === 'LISTENING'
              ? 'Continuous: Listening (EN/తెలుగు/हिन्दी)'
              : conversationState === 'PROCESSING'
              ? 'Continuous: Aura Thinking...'
              : conversationState === 'RESPONDING' || isSpeaking
              ? 'Continuous: Aura Speaking...'
              : conversationState === 'PAUSED'
              ? 'Continuous: Paused'
              : 'Continuous Active'}
          </span>
        </button>
      )}

      {/* Visible Wake-Word Standby / One-Tap Enable Chip when minimized */}
      {!isOpen && !isContinuousMode && !isListening && !isSpeaking && hasWakeWordSupport && (
        <button
          type="button"
          onClick={() => {
            if (wakeWordStatus === 'listening') {
              toggleAura();
            } else {
              void setVoicePreferences({
                wakeWordEnabled: true,
                voiceOutputEnabled: true,
                autoSubmitVoice: true,
              });
            }
          }}
          className={`mb-2 ml-auto flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[11px] font-bold shadow-md border transition-colors ${
            wakeWordStatus === 'listening'
              ? 'bg-white text-[#0F766E] border-[#0F766E]/30 hover:bg-[#F0FDF4]'
              : wakeWordStatus === 'error' || wakeWordStatus === 'denied'
              ? 'bg-red-50 text-red-700 border-red-200 hover:bg-red-100'
              : 'bg-white text-[#285F9C] border-[#285F9C]/30 hover:bg-[#EBF2FA]'
          }`}
        >
          <span
            className={`w-2 h-2 rounded-full ${
              wakeWordStatus === 'listening'
                ? 'bg-[#0F766E] animate-pulse'
                : wakeWordStatus === 'error' || wakeWordStatus === 'denied'
                ? 'bg-red-600'
                : 'bg-[#285F9C]'
            }`}
          />
          <span>
            {wakeWordStatus === 'listening'
              ? `Say "${wakePhrase}"`
              : wakeWordStatus === 'denied'
              ? `Allow Mic for "${wakePhrase}"`
              : wakeWordEnabled
              ? `Tap to Activate "${wakePhrase}"`
              : `Enable "${wakePhrase}" & allow mic`}
          </span>
        </button>
      )}

      {/* Accessible Tooltip Badge (positioned to the left of the button) */}
      <div
        id="aura-button-tooltip"
        role="tooltip"
        className={`absolute right-full mr-3 top-1/2 -translate-y-1/2 px-3 py-1.5 rounded-xl bg-white border border-[#DCE4EC] text-[#24364B] font-bold text-xs shadow-md whitespace-nowrap pointer-events-none transition-all duration-200 ${
          isOpen ? 'opacity-0 scale-95 pointer-events-none' : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 scale-100'
        }`}
      >
        <div className="flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-[#285F9C]" />
          <span>
            {wakeWordStatus === 'listening' ? `Talk to Aura (Say "${wakePhrase}")` : 'Talk to Aura'}
          </span>
        </div>
      </div>

      {/* Main Floating Assistant Button */}
      <button
        type="button"
        onClick={toggleAura}
        aria-label={isOpen ? 'Close Aura Assistant' : 'Talk to Aura, Clinical AI Companion'}
        aria-describedby="aura-button-tooltip"
        aria-haspopup="dialog"
        aria-expanded={isOpen}
        className={`group relative w-14 h-14 sm:w-16 sm:h-16 rounded-full flex items-center justify-center border-2 border-white shadow-xl transition-all duration-200 focus:outline-none focus-visible:ring-4 focus-visible:ring-[#285F9C]/50 active:scale-95 ${
          isOpen
            ? 'bg-[#24364B] text-white hover:bg-[#1A2837]'
            : isListening
            ? 'bg-red-500 text-white animate-pulse'
            : isSpeaking
            ? 'bg-[#285F9C] text-white ring-4 ring-[#285F9C]/30'
            : 'bg-[#285F9C] text-white hover:bg-[#1E4B7E] hover:shadow-2xl'
        }`}
      >
        {/* Pulsing Aura Ring when idle */}
        {!isOpen && !isListening && (
          <span className="absolute inset-0 rounded-full bg-[#285F9C]/25 animate-ping pointer-events-none duration-1000" />
        )}

        {/* Icon */}
        {isOpen ? (
          <X className="w-6 h-6 transition-transform duration-200 group-hover:rotate-90" />
        ) : (
          <div className="relative flex items-center justify-center">
            <Bot className="w-7 h-7 sm:w-8 sm:h-8" />
            <Sparkles className="w-3.5 h-3.5 absolute -top-1 -right-1 text-yellow-300 animate-pulse" />
          </div>
        )}

        {/* Live Audio / Status Pill Indicator */}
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
  );
};

