import React, { useEffect, useState, useRef } from 'react';
import { useAppStore } from '../../store';
import { useAuraStore } from '../../store/auraStore';
import { auraService } from '../../services/aura.service';
import { auraBridge } from '../../services/auraBridge.service';
import { medicationService } from '../../services/medication.service';
import {
  AuraLanguage,
  AuraLanguagePreference,
  ChatConversation,
  ChatMessage,
  MedicationDose,
} from '../../types';
import { AuraMessageText } from '../../components/aura/AuraMessageText';
import { AuraDraftEditorCard } from '../../components/aura/AuraDraftEditorCard';
import {
  AuraCaregiverEmailCard,
  AuraEmergencyBanner,
  hasCaregiverEmailAlert,
  isEmergencyMessage,
} from '../../components/aura/AuraEmergencyBanner';
import {
  BilingualVoiceController,
  detectMessageLanguage,
  isEmergencyPhrase,
  isVoiceInputSupported,
  speakWithBackendVoiceOrFallback,
} from '../../utils/auraVoice';
import {
  Bot,
  Send,
  Sparkles,
  Info,
  Clock,
  Plus,
  MessageSquare,
  ShieldCheck,
  User,
  Pill,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Languages,
} from 'lucide-react';

const LANGUAGE_OPTIONS: { id: AuraLanguagePreference; label: string }[] = [
  { id: 'auto', label: 'Auto' },
  { id: 'en', label: 'English' },
  { id: 'te', label: 'తెలుగు' },
  { id: 'hi', label: 'हिन्दी' },
];

const SUGGESTED_QUERIES_BY_LANG: Record<AuraLanguagePreference, string[]> = {
  auto: [
    'What medicines should I take today?',
    'ఈరోజు నా మందులు ఏమిటి?',
    'आज की दवाइयाँ दिखाएँ',
    'నాకు తలనొప్పిగా ఉంది',
    'मेरे सिर में दर्द है',
  ],
  en: [
    'What medicines should I take today?',
    'Summarize my lab reports',
    'Add headache to body map',
    'Upcoming doctor appointments',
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

export const AuraPage: React.FC = () => {
  const { user, addToast } = useAppStore();
  const {
    wakeWordStatus,
    wakePhrase,
    hasWakeWordSupport,
    setVoicePreferences,
    startContinuousConversation,
  } = useAuraStore();
  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string>('conv_today');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputText, setInputText] = useState<string>('');
  const [selectedLanguage, setSelectedLanguage] = useState<AuraLanguagePreference>('auto');
  const [pendingVoiceLanguage, setPendingVoiceLanguage] = useState<AuraLanguage | null>(null);
  const [isTyping, setIsTyping] = useState<boolean>(false);
  const [doses, setDoses] = useState<MedicationDose[]>([]);
  const [isListening, setIsListening] = useState<boolean>(false);
  const [isTranscribing, setIsTranscribing] = useState<boolean>(false);
  const [voiceEnabled, setVoiceEnabled] = useState<boolean>(true);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const voiceControllerRef = useRef<BilingualVoiceController>(new BilingualVoiceController());

  useEffect(() => {
    const fetchInit = async () => {
      try {
        const [convs, ds] = await Promise.all([
          auraService.getConversations(),
          medicationService.getTodayDoses(),
        ]);
        setConversations(convs);
        setDoses(ds);
        if (convs.length > 0) {
          const msgs = await auraService.getMessages(convs[0].id);
          setMessages(msgs);
          setActiveConversationId(convs[0].id);
        }
      } catch (err) {
        console.error('Failed to load Aura initial state', err);
      }
    };
    fetchInit();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  useEffect(() => {
    const controller = voiceControllerRef.current;
    return () => {
      controller.abort();
    };
  }, []);

  // Voice speech synthesis (auto-detects English, Telugu, or Hindi per reply)
  const speakText = (text: string) => {
    if (!voiceEnabled) return;
    void speakWithBackendVoiceOrFallback(text);
  };

  // Unified multilingual voice input (English, Telugu, Hindi)
  const toggleSpeechRecognition = () => {
    if (!isVoiceInputSupported()) {
      addToast({
        type: 'warning',
        title: 'Voice Input',
        message: 'Voice input is not supported in this browser. Please type in English, Telugu, or Hindi.',
      });
      return;
    }

    if (isListening) {
      if (inputText.trim()) {
        voiceControllerRef.current.stop();
      } else {
        voiceControllerRef.current.abort();
        setIsListening(false);
      }
      return;
    }

    useAuraStore.getState().stopWakeWordListener();
    const baseText = inputText.trim();

    voiceControllerRef.current.start(
      {
        onListeningChange: setIsListening,
        onTranscribingChange: setIsTranscribing,
        onInterimTranscript: (interim) => {
          setInputText(baseText ? `${baseText} ${interim}` : interim);
        },
        onTranscript: (transcript, detectedLang) => {
          const resolvedLang = detectedLang || detectMessageLanguage(transcript);
          const trimmed = transcript.trim();
          if (!trimmed) return;
          if (isEmergencyPhrase(trimmed)) {
            setInputText('');
            setPendingVoiceLanguage(null);
            void handleSendMessage(trimmed, resolvedLang);
            return;
          }
          const combined = baseText ? `${baseText} ${trimmed}` : trimmed;
          setInputText(combined);
          setPendingVoiceLanguage(resolvedLang);
        },
        onError: (title, message, type = 'warning') => {
          addToast({ type, title, message });
        },
      },
      { language: selectedLanguage }
    );
  };

  const handleSelectConversation = async (convId: string) => {
    setActiveConversationId(convId);
    try {
      const msgs = await auraService.getMessages(convId);
      setMessages(msgs);
    } catch (err) {
      console.error(err);
    }
  };

  const handleSendMessage = async (textToSend?: string, overrideLang?: AuraLanguage) => {
    const text = (textToSend || inputText).trim();
    if (!text) return;

    const voiceHint = overrideLang ?? (!textToSend ? pendingVoiceLanguage : null);
    const detectedLang = detectMessageLanguage(text);
    const effectiveLang: AuraLanguage | undefined =
      selectedLanguage !== 'auto'
        ? selectedLanguage
        : detectedLang !== 'en'
        ? detectedLang
        : voiceHint || undefined;

    setInputText('');
    setPendingVoiceLanguage(null);
    setIsTyping(true);

    try {
      const { userMsg, auraMsg } = await auraService.sendMessage(
        activeConversationId,
        text,
        effectiveLang
      );
      const resolvedConvId = userMsg?.conversationId || auraMsg?.conversationId || activeConversationId;
      if (resolvedConvId && resolvedConvId !== activeConversationId) {
        setActiveConversationId(resolvedConvId);
      }
      setMessages((prev) => [...prev, userMsg]);
      setConversations((prev) => {
        const snippet = auraMsg.content.slice(0, 60) + (auraMsg.content.length > 60 ? '...' : '');
        const exists = prev.some((c) => c.id === resolvedConvId);
        if (exists) {
          return prev.map((c) =>
            c.id === resolvedConvId ? { ...c, lastMessageSnippet: snippet, updatedAt: new Date().toISOString() } : c
          );
        }
        return [
          {
            id: resolvedConvId,
            title: 'Aura Wellness Chat',
            lastMessageSnippet: snippet,
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString(),
          },
          ...prev,
        ];
      });

      setTimeout(() => {
        setMessages((prev) => [...prev, auraMsg]);
        setIsTyping(false);
        speakText(auraMsg.content);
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
            addToast({
              type: 'error',
              title: 'Emergency SOS Email Triggered',
              message:
                contactCount > 0
                  ? `Automatic SOS alert sent to ${contactCount} emergency contact(s). Please call 112 / 108 immediately.`
                  : 'Emergency SOS alert logged. Please call 112 / 108 immediately.',
            });
          }
        }
      }, 300);
    } catch {
      setIsTyping(false);
      addToast({
        type: 'error',
        title: 'Network Timeout',
        message: 'Could not send message to Aura Assistant.',
      });
    }
  };

  const handleConfirmDraft = async (
    messageId: string,
    actionId?: string,
    draftType?: string,
    updates?: Record<string, any>
  ) => {
    try {
      let result: any;
      if (actionId) {
        result = await auraService.confirmAction(actionId, updates);
      } else {
        result = await auraService.confirmSymptomDraft(messageId, updates);
      }
      setMessages((prev) =>
        prev.map((m) =>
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
        )
      );
      auraBridge.notifyDataChanged(draftType || 'health_record', 'confirmed');
      if (draftType === 'medication' || draftType === 'dose') {
        medicationService.getTodayDoses().then(setDoses).catch(() => {});
      }
      const labelByType: Record<string, string> = {
        medication: 'Medication Added',
        symptom: 'Symptom Record Verified',
        appointment: 'Appointment Updated',
        dose: 'Medication Dose Updated',
        check_in: 'Daily Check-In Saved',
        emergency_contact: 'Emergency Contact Saved',
      };
      addToast({
        type: 'success',
        title: labelByType[draftType || ''] || 'Record Saved',
        message: result?.message || 'Your health record was verified and synchronized successfully.',
      });
    } catch (err: any) {
      addToast({
        type: 'error',
        title: 'Confirmation Error',
        message: err?.response?.data?.detail || 'Could not confirm draft record.',
      });
    }
  };

  const handleCancelDraft = async (messageId: string, actionId?: string) => {
    try {
      if (actionId) {
        await auraService.cancelAction(actionId);
      }
    } catch {
      // Mark discarded locally even if already expired/cancelled
    } finally {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === messageId && m.structuredDraft
            ? {
                ...m,
                structuredDraft: {
                  ...m.structuredDraft,
                  status: 'discarded',
                },
              }
            : m
        )
      );
      addToast({
        type: 'info',
        title: 'Draft Discarded',
        message: 'The proposed record change was discarded.',
      });
    }
  };

  const handleNewConsultation = () => {
    const newConv: ChatConversation = {
      id: `conv_${Date.now()}`,
      title: 'New Health Consultation',
      lastMessageSnippet: 'Started new consultation with Aura...',
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };
    setConversations((prev) => [newConv, ...prev]);
    setActiveConversationId(newConv.id);
    setMessages([
      {
        id: `msg_welcome_${Date.now()}`,
        conversationId: newConv.id,
        sender: 'aura',
        content: `Good day, ${user.name.split(' ')[0]} ji. I am ready for your new inquiry. How are you feeling right now? You can mention any symptoms, medication questions, or recent test results.`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
  };

  const SUGGESTED_QUERIES = SUGGESTED_QUERIES_BY_LANG[selectedLanguage];

  return (
    <div className="w-full max-w-[1520px] mx-auto pb-8">
      {/* 3-Column Clinical Architecture */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* PANEL 1: Left Consultation Sessions List (3 cols) */}
        <div className="lg:col-span-3 flex flex-col gap-4">
          <div className="bg-surface-container-lowest p-4 rounded-2xl border border-outline-variant/30 shadow-xs flex flex-col gap-3">
            <div className="flex items-center justify-between pb-2 border-b border-outline-variant/20">
              <div className="flex items-center gap-2">
                <MessageSquare className="w-5 h-5 text-primary" />
                <span className="font-bold text-sm text-on-surface">Consultations</span>
              </div>
              <button
                type="button"
                onClick={handleNewConsultation}
                className="h-8 px-2.5 rounded-lg bg-surface-container hover:bg-surface-container-high text-primary font-bold text-xs flex items-center gap-1 transition-colors"
                title="Start new consultation session"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>New</span>
              </button>
            </div>

            {/* Conversation List */}
            <div className="flex flex-col gap-1.5 max-h-[380px] overflow-y-auto pr-1">
              {conversations.map((c) => {
                const isActive = c.id === activeConversationId;
                return (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => handleSelectConversation(c.id)}
                    className={`w-full p-2.5 rounded-xl text-left transition-all ${
                      isActive
                        ? 'bg-surface-container-low border border-primary/30 shadow-xs'
                        : 'hover:bg-surface-container-low/50 border border-transparent'
                    }`}
                  >
                    <p className={`text-xs font-bold truncate ${isActive ? 'text-primary' : 'text-on-surface'}`}>
                      {c.title}
                    </p>
                    <p className="text-[11px] text-secondary truncate mt-0.5">
                      {c.lastMessageSnippet}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Clinical Safety Guarantee */}
          <div className="bg-surface-container-low p-4 rounded-2xl border border-outline-variant/30 flex flex-col gap-2">
            <div className="flex items-center gap-2 text-primary font-bold text-xs">
              <ShieldCheck className="w-4 h-4" />
              <span>Geriatric Clinical Safeguard</span>
            </div>
            <p className="text-[11px] text-secondary leading-relaxed">
              Aura assists with clarification, structured documentation, and triage screening. Aura will never diagnose an emergency or prescribe medicines autonomously.
            </p>
          </div>
        </div>

        {/* PANEL 2: Main Active Chat Stream (6 cols) */}
        <div className="lg:col-span-6 bg-surface-container-lowest rounded-2xl border border-outline-variant/30 shadow-xs flex flex-col h-[700px] overflow-hidden">
          {/* Header */}
          <div className="px-5 py-3.5 bg-surface-container-lowest border-b border-outline-variant/20 flex flex-wrap items-center justify-between gap-2 shrink-0">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-primary text-white flex items-center justify-center font-bold shadow-xs">
                <Bot className="w-6 h-6" />
              </div>
              <div className="flex flex-col">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-sm text-on-surface">Aura Assistant</span>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-surface-container text-primary font-semibold">
                    Clinical SaaS
                  </span>
                </div>
                <span className="text-xs text-secondary flex items-center gap-1.5 mt-0.5">
                  <span className="w-2 h-2 rounded-full bg-tertiary" />
                  English • తెలుగు • हिन्दी clinical companion
                </span>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {hasWakeWordSupport && (
                <button
                  type="button"
                  onClick={() =>
                    void setVoicePreferences({
                      wakeWordEnabled: wakeWordStatus !== 'listening',
                      voiceOutputEnabled: true,
                      autoSubmitVoice: true,
                    })
                  }
                  className={`px-2.5 py-1.5 rounded-lg text-[11px] font-bold flex items-center gap-1.5 border transition-colors ${
                    wakeWordStatus === 'listening'
                      ? 'bg-teal-50 text-teal-800 border-teal-300 hover:bg-teal-100'
                      : 'bg-surface text-primary border-outline-variant/40 hover:bg-surface-container'
                  }`}
                  title={
                    wakeWordStatus === 'listening'
                      ? `"${wakePhrase}" hands-free listening is active`
                      : `Activate "${wakePhrase}" hands-free voice`
                  }
                >
                  <span
                    className={`w-2 h-2 rounded-full ${
                      wakeWordStatus === 'listening' ? 'bg-teal-600 animate-pulse' : 'bg-slate-400'
                    }`}
                  />
                  <span>{wakeWordStatus === 'listening' ? `"${wakePhrase}" ON` : `Enable "${wakePhrase}"`}</span>
                </button>
              )}
              <button
                type="button"
                onClick={() =>
                  void startContinuousConversation(
                    selectedLanguage !== 'auto' ? selectedLanguage : undefined
                  )
                }
                className="px-2.5 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-[11px] font-bold flex items-center gap-1 transition-colors"
                title="Start hands-free continuous multilingual voice conversation"
              >
                <Mic className="w-3.5 h-3.5" />
                <span>Hands-Free</span>
              </button>
              <div
                role="group"
                aria-label="Aura response language"
                className="flex items-center gap-1 bg-surface p-0.5 rounded-lg border border-outline-variant/40"
              >
                <Languages className="w-3.5 h-3.5 text-primary ml-1.5 mr-0.5 shrink-0" />
                {LANGUAGE_OPTIONS.map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setSelectedLanguage(opt.id)}
                    className={`px-2 py-1 rounded-md text-[11px] font-bold transition-colors ${
                      selectedLanguage === opt.id
                        ? 'bg-primary text-white shadow-2xs'
                        : 'text-secondary hover:text-primary hover:bg-surface-container'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
              <button
                type="button"
                onClick={() => setVoiceEnabled(!voiceEnabled)}
                className={`p-2 rounded-lg transition-colors ${
                  voiceEnabled ? 'text-primary bg-surface-container' : 'text-secondary hover:bg-slate-100'
                }`}
                title={voiceEnabled ? 'Voice responses ON' : 'Voice responses OFF'}
              >
                {voiceEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Messages Stream */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-surface/50">
            {messages.map((m) => {
              const isUser = m.sender === 'user';
              const isEmergencyMsg = isEmergencyMessage(m);
              return (
                <div
                  key={m.id}
                  className={`flex flex-col ${isUser ? 'items-end' : 'items-start'} max-w-[88%] ${
                    isUser ? 'ml-auto' : 'mr-auto'
                  }`}
                >
                  <div
                    className={`p-4 rounded-2xl text-xs sm:text-sm leading-relaxed ${
                      isUser
                        ? 'bg-primary text-white rounded-br-xs shadow-xs'
                        : isEmergencyMsg
                        ? 'bg-[#FFF5F5] text-on-surface border-2 border-red-600 rounded-bl-xs shadow-xs'
                        : 'bg-white text-on-surface border border-outline-variant/30 rounded-bl-xs shadow-xs'
                    }`}
                  >
                    <AuraMessageText content={m.content} isUser={isUser} />

                    {isEmergencyMsg && (
                      <AuraEmergencyBanner
                        message={m}
                        language={detectMessageLanguage(m.content)}
                      />
                    )}

                    {!isEmergencyMsg && hasCaregiverEmailAlert(m) && (
                      <AuraCaregiverEmailCard
                        message={m}
                        language={detectMessageLanguage(m.content)}
                      />
                    )}

                    {/* Interactive Editable Draft Card */}
                    {m.structuredDraft && (
                      <AuraDraftEditorCard
                        messageId={m.id}
                        draft={m.structuredDraft}
                        language={detectMessageLanguage(m.content)}
                        onConfirm={handleConfirmDraft}
                        onDiscard={handleCancelDraft}
                      />
                    )}
                  </div>

                  <span className="text-[10px] text-secondary mt-1 px-1">
                    {m.timestamp || 'Just now'}
                  </span>
                </div>
              );
            })}

            {isTyping && (
              <div className="flex items-center gap-2 p-3 rounded-2xl bg-white border border-outline-variant/30 text-xs text-secondary w-fit shadow-xs">
                <Bot className="w-4 h-4 text-primary animate-pulse" />
                <span>Aura is analyzing clinical context...</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Quick Query Suggestions */}
          <div className="px-5 py-2 bg-surface-container-lowest border-t border-outline-variant/20 flex items-center gap-2 overflow-x-auto">
            <span className="text-[11px] font-bold text-secondary shrink-0">Try asking:</span>
            {SUGGESTED_QUERIES.map((q, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => handleSendMessage(q)}
                className="text-[11px] px-2.5 py-1 rounded-full bg-surface-container hover:bg-surface-container-high text-on-surface truncate transition-colors shrink-0"
              >
                {q}
              </button>
            ))}
          </div>

          {/* Message Input Composer */}
          <div className="p-4 bg-surface-container-lowest border-t border-outline-variant/30 shrink-0 space-y-2">
            {isListening && (
              <div className="px-3 py-1.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-semibold flex items-center justify-between">
                <span>Listening in English, తెలుగు, or हिन्दी... Auto-stops when you pause (or click Done)</span>
                <button
                  type="button"
                  onClick={toggleSpeechRecognition}
                  className="px-2 py-0.5 rounded bg-white border border-red-300 text-red-700 font-bold text-[11px]"
                >
                  Done
                </button>
              </div>
            )}
            {isTranscribing && !isListening && (
              <div className="px-3 py-1.5 rounded-lg bg-surface-container text-xs text-primary font-semibold">
                Detecting English / తెలుగు / हिन्दी and transcribing voice...
              </div>
            )}
            <div className="flex items-center gap-2 bg-surface rounded-xl p-1.5 border border-outline-variant/40 focus-within:ring-2 focus-within:ring-primary focus-within:bg-white transition-all">
              <button
                type="button"
                onClick={toggleSpeechRecognition}
                disabled={isTranscribing}
                className={`p-2 rounded-lg transition-colors shrink-0 disabled:opacity-50 ${
                  isListening
                    ? 'bg-red-500 text-white animate-pulse'
                    : 'text-secondary hover:bg-slate-100 hover:text-primary'
                }`}
                title={isListening ? 'Done speaking' : 'Speak in English, తెలుగు, or हिन्दी'}
              >
                {isListening ? <Mic className="w-5 h-5" /> : <Mic className="w-5 h-5 opacity-70" />}
              </button>

              <input
                type="text"
                value={inputText}
                onChange={(e) => {
                  setInputText(e.target.value);
                  setPendingVoiceLanguage(null);
                }}
                onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
                placeholder={
                  selectedLanguage === 'te'
                    ? 'తెలుగులో టైప్ చేయండి లేదా మాట్లాడండి (మందులు, లక్షణాలు, రిపోర్టులు)...'
                    : selectedLanguage === 'hi'
                    ? 'हिन्दी में टाइप करें या बोलें (दवाइयाँ, लक्षण, रिपोर्ट)...'
                    : 'Type or speak in English, తెలుగు, or हिन्दी (symptoms, medicines, reports)...'
                }
                className="flex-1 min-h-[44px] px-2 bg-transparent text-xs sm:text-sm text-on-surface placeholder:text-secondary focus:outline-none"
              />

              <button
                type="button"
                onClick={() => handleSendMessage()}
                disabled={!inputText.trim() || isTyping}
                className="h-11 px-4 rounded-lg bg-primary hover:bg-primary-container disabled:opacity-50 text-white font-bold text-xs flex items-center gap-1.5 transition-colors shadow-xs shrink-0"
              >
                <span>Send</span>
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        {/* PANEL 3: Active Health Context (Right col, 3 cols) */}
        <div className="lg:col-span-3 flex flex-col gap-4">
          {/* Patient Card */}
          <div className="bg-surface-container-lowest p-5 rounded-2xl border border-outline-variant/30 shadow-xs flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-secondary">
                Active Elder Record
              </span>
              <span className="px-2 py-0.5 rounded-full bg-tertiary-container/15 text-tertiary font-bold text-[11px]">
                Active Care
              </span>
            </div>

            <div className="flex items-center gap-3 pt-1">
              <div className="w-12 h-12 rounded-full bg-primary text-white flex items-center justify-center font-bold text-sm shadow-xs">
                {user.name.split(' ').map((n) => n[0]).join('')}
              </div>
              <div className="flex flex-col min-w-0">
                <span className="text-base font-bold text-on-surface truncate">{user.name}</span>
                <span className="text-xs text-secondary">
                  Age {user.age} • {user.gender} • {user.city}
                </span>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100 flex flex-col gap-1 text-xs">
              <div className="flex justify-between">
                <span className="text-secondary">Primary Doctor:</span>
                <span className="font-semibold text-on-surface">{user.primaryDoctor?.name || 'Dr. Example'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-secondary">Caregiver Sync:</span>
                <span className="font-semibold text-primary">{user.primaryCaregiver?.name || 'Caregiver Example'}</span>
              </div>
            </div>
          </div>

          {/* Cross-Referencing Medications Today */}
          <div className="bg-surface-container-lowest p-5 rounded-2xl border border-outline-variant/30 shadow-xs flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-on-surface">Medications Today</span>
              <Pill className="w-4 h-4 text-primary" />
            </div>

            <div className="space-y-2">
              {doses.slice(0, 3).map((d) => (
                <div key={d.id} className="p-2.5 rounded-xl bg-surface-container-low flex items-center justify-between text-xs">
                  <div>
                    <p className="font-bold text-on-surface">{d.medicationName}</p>
                    <p className="text-[11px] text-secondary">{d.scheduledTime} • {d.instructions.replace('_', ' ')}</p>
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded-full font-bold text-[10px] ${
                      d.status === 'taken' ? 'bg-[#EBF4EF] text-[#3B8664]' : 'bg-surface-container text-secondary'
                    }`}
                  >
                    {d.status === 'taken' ? 'Taken' : 'Due'}
                  </span>
                </div>
              ))}
            </div>

            <div className="pt-2 border-t border-slate-100 text-[11px] text-secondary flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-primary" />
              <span>Aura automatically cross-checks drug timings.</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuraPage;
