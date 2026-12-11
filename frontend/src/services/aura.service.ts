import {
  AuraLanguage,
  AuraLanguagePreference,
  ChatConversation,
  ChatMessage,
  Symptom,
  ContinuousConversationSession,
  ContinuousConversationMessageResult,
} from '../types';
import { apiClient, USE_MOCK_API, mockDelay } from './api';
import { mockDb } from '../mocks/mockDb';

export const auraService = {
  async getConversations(): Promise<ChatConversation[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getConversations(), 200);
    }
    const response = await apiClient.get('/api/v1/aura/conversations');
    return response.data;
  },

  async getMessages(conversationId: string): Promise<ChatMessage[]> {
    if (USE_MOCK_API) {
      return mockDelay(mockDb.getMessages(conversationId), 200);
    }
    const response = await apiClient.get(`/api/v1/aura/conversations/${conversationId}/messages`);
    return response.data;
  },

  async sendMessage(
    conversationId: string,
    content: string,
    language?: AuraLanguagePreference
  ): Promise<{ userMsg: ChatMessage; auraMsg: ChatMessage }> {
    if (USE_MOCK_API) {
      const result = mockDb.sendMessage(conversationId, content);
      return mockDelay(result, 450);
    }
    const payload: Record<string, any> = { content };
    if (language && language !== 'auto') {
      payload.language = language;
    }
    const response = await apiClient.post(
      `/api/v1/aura/conversations/${conversationId}/messages`,
      payload
    );
    return response.data;
  },

  async confirmSymptomDraft(messageId: string, updates?: Record<string, any>): Promise<Symptom> {
    if (USE_MOCK_API) {
      const created = mockDb.confirmAuraSymptomDraft(messageId);
      if (!created) throw new Error('Draft not found or already confirmed');
      return mockDelay(created, 300);
    }
    const body = updates && Object.keys(updates).length > 0 ? { updates } : undefined;
    const response = await apiClient.post(`/api/v1/aura/messages/${messageId}/confirm-draft`, body);
    return response.data;
  },

  async confirmAction(actionId: string, updates?: Record<string, any>): Promise<any> {
    if (USE_MOCK_API) {
      return mockDelay({ status: 'confirmed', message: 'Action confirmed' }, 300);
    }
    const body = updates && Object.keys(updates).length > 0 ? { updates } : undefined;
    const response = await apiClient.post(`/api/v1/chat/actions/${actionId}/confirm`, body);
    return response.data;
  },

  async cancelAction(actionId: string): Promise<any> {
    if (USE_MOCK_API) {
      return mockDelay({ status: 'cancelled', message: 'Action cancelled' }, 200);
    }
    const response = await apiClient.post(`/api/v1/chat/actions/${actionId}/cancel`);
    return response.data;
  },

  async deleteConversation(conversationId: string): Promise<void> {
    if (USE_MOCK_API) {
      return mockDelay(undefined, 200);
    }
    await apiClient.delete(`/api/v1/chat/conversations/${conversationId}`);
  },

  async transcribeVoice(
    audioBlob: Blob,
    language: AuraLanguagePreference = 'auto'
  ): Promise<{ text: string; language?: string; detectedLanguage?: string; duration?: number }> {
    if (USE_MOCK_API) {
      return mockDelay({ text: 'Hello Aura, what medicines do I take today?', language: 'en', duration: 2.5 }, 400);
    }
    const mime = (audioBlob.type || '').toLowerCase();
    let filename = 'recording.wav';
    if (mime.includes('webm')) filename = 'recording.webm';
    else if (mime.includes('ogg')) filename = 'recording.ogg';
    else if (mime.includes('mp4') || mime.includes('m4a')) filename = 'recording.m4a';
    else if (mime.includes('mpeg') || mime.includes('mp3')) filename = 'recording.mp3';

    const formData = new FormData();
    formData.append('file', audioBlob, filename);
    if (language && language !== 'auto') {
      formData.append('language', language);
    }
    const response = await apiClient.post('/api/v1/aura/voice/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  async synthesizeSpeechWithEngine(
    text: string,
    language: string = 'te-IN'
  ): Promise<{ blob: Blob; engine: 'sarvam_neha' | 'piper' | 'fallback_chime' | string }> {
    if (USE_MOCK_API) {
      return { blob: new Blob([], { type: 'audio/wav' }), engine: 'fallback_chime' };
    }
    const response = await apiClient.post(
      '/api/v1/aura/voice/speak',
      { text, language },
      { responseType: 'blob' }
    );
    const engineHeader =
      response.headers?.['x-tts-engine'] || response.headers?.['X-TTS-Engine'] || 'fallback_chime';
    const rawEngine = String(engineHeader).toLowerCase();
    const engine = rawEngine.includes('sarvam')
      ? 'sarvam_neha'
      : rawEngine.includes('piper')
      ? 'piper'
      : rawEngine;
    return {
      blob: response.data,
      engine,
    };
  },

  async synthesizeSpeech(text: string, language: string = 'te-IN'): Promise<Blob> {
    const result = await this.synthesizeSpeechWithEngine(text, language);
    return result.blob;
  },

  async startContinuousConversation(
    language?: AuraLanguagePreference,
    title?: string
  ): Promise<ContinuousConversationSession> {
    const payload: Record<string, any> = { mode: 'continuous' };
    if (language && language !== 'auto') payload.language = language;
    if (title) payload.title = title;

    if (USE_MOCK_API) {
      const convId = `conv_${Date.now()}`;
      const lang: AuraLanguage = language === 'te' ? 'te' : language === 'hi' ? 'hi' : 'en';
      const welcomeMsg: ChatMessage = {
        id: `msg_welcome_${Date.now()}`,
        conversationId: convId,
        sender: 'aura',
        content:
          lang === 'te'
            ? 'చెప్పండి, నేను వింటున్నాను. మీ ఆరోగ్యం గురించి ఏమి తెలుసుకోవాలనుకుంటున్నారు?'
            : lang === 'hi'
            ? 'जी, मैं सुन रही हूँ। आप किस बारे में बात करना चाहेंगे?'
            : 'I am here and listening. What would you like help with?',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      return mockDelay(
        {
          sessionId: convId,
          title: title || 'Continuous Consultation',
          initialMessage: welcomeMsg,
          detectedLanguage: lang,
          conversationState: 'LISTENING',
        },
        250
      );
    }

    const response = await apiClient.post('/api/v1/aura/conversation/start', payload);
    return response.data;
  },

  async sendContinuousMessage(
    sessionId: string,
    content: string,
    language?: AuraLanguagePreference,
    isInterruption: boolean = false
  ): Promise<ContinuousConversationMessageResult> {
    const payload: Record<string, any> = {
      sessionId,
      content,
      isInterruption,
    };
    if (language && language !== 'auto') payload.language = language;

    if (USE_MOCK_API) {
      const mockResult = mockDb.sendMessage(sessionId, content);
      const lang: AuraLanguage = language === 'te' ? 'te' : language === 'hi' ? 'hi' : 'en';
      return mockDelay(
        {
          sessionId,
          userMessage: mockResult.userMsg,
          auraMessage: mockResult.auraMsg,
          detectedLanguage: lang,
          conversationState: 'RESPONDING',
          isExplicitEnd: false,
        },
        400
      );
    }

    const response = await apiClient.post('/api/v1/aura/conversation/message', payload);
    return response.data;
  },

  async endContinuousConversation(
    sessionId?: string,
    reason?: string,
    language?: AuraLanguagePreference
  ): Promise<{ sessionId: string; success: boolean; conversationState: 'ENDED'; farewellMessage: string }> {
    const payload: Record<string, any> = {};
    if (sessionId) payload.sessionId = sessionId;
    if (reason) payload.reason = reason;
    if (language && language !== 'auto') payload.language = language;

    if (USE_MOCK_API) {
      const lang: AuraLanguage = language === 'te' ? 'te' : language === 'hi' ? 'hi' : 'en';
      return mockDelay(
        {
          sessionId: sessionId || 'session_ended',
          success: true,
          conversationState: 'ENDED',
          farewellMessage:
            lang === 'te'
              ? 'ఖచ్చితంగా! మీతో మాట్లాడినందుకు చాలా సంతోషం. ఆరోగ్యాన్ని జాగ్రత్తగా చూసుకోండి. నమస్తే!'
              : lang === 'hi'
              ? 'बिल्कुल! आपसे बात करके बहुत अच्छा लगा। कृपया अपने स्वास्थ्य का ध्यान रखें। नमस्ते!'
              : 'Certainly! It was a pleasure speaking with you today. Take good care of your health. Goodbye!',
        },
        200
      );
    }

    const response = await apiClient.post('/api/v1/aura/conversation/end', payload);
    return response.data;
  },

  async getContinuousSession(sessionId: string): Promise<ChatConversation> {
    if (USE_MOCK_API) {
      const conv = mockDb.getConversations().find((c) => c.id === sessionId);
      return mockDelay(conv || ({} as ChatConversation), 200);
    }
    const response = await apiClient.get(`/api/v1/aura/conversation/${sessionId}`);
    return response.data;
  },
};



