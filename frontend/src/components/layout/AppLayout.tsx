import React, { useEffect } from 'react';
import { Navigate, Outlet, useNavigate } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';
import { ToastContainer } from '../common/ToastContainer';
import { SosModal } from '../common/SosModal';
import { AuraAssistant } from '../AuraAssistant';
import { MedicationReminderModal } from '../common/MedicationReminderModal';
import { useAppStore } from '../../store';
import { useAuraStore } from '../../store/auraStore';
import { hasAuthToken, USE_MOCK_API } from '../../services/api';

export const AppLayout: React.FC = () => {
  const { fontSize, highContrast, user } = useAppStore();
  const navigate = useNavigate();
  const isAuthenticated = Boolean(user?.id && (USE_MOCK_API || hasAuthToken()));

  useEffect(() => {
    const onUnauthorized = () => {
      useAuraStore.getState().closeAura();
      useAppStore.getState().addToast({
        type: 'info',
        title: 'Session Refreshed',
        message: 'Please sign in again to continue talking with Aura.',
      });
      navigate('/login', { replace: true });
    };
    window.addEventListener('senior-sathi:unauthorized', onUnauthorized);
    return () => window.removeEventListener('senior-sathi:unauthorized', onUnauthorized);
  }, [navigate]);

  useEffect(() => {
    if (!isAuthenticated) return;
    void useAuraStore.getState().syncVoicePreferences();
  }, [
    isAuthenticated,
    user?.id,
    user?.preferences?.wakeWordEnabled,
    user?.preferences?.wakePhrase,
    user?.preferences?.autoVoiceResponse,
    user?.preferences?.autoSubmitVoice,
    user?.preferences?.voiceSilenceTimeoutMs,
  ]);

  useEffect(() => {
    const onVisibilityChange = () => {
      const auraState = useAuraStore.getState();
      if (!auraState.wakeWordEnabled) return;
      if (document.visibilityState === 'hidden') {
        auraState.stopWakeWordListener();
      } else if (
        auraState.micPermissionStatus !== 'denied' &&
        !auraState.isContinuousMode &&
        !auraState.isListening &&
        !auraState.isSpeaking &&
        !auraState.isTyping
      ) {
        auraState.startWakeWordListener();
      }
    };
    document.addEventListener('visibilitychange', onVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', onVisibilityChange);
    };
  }, []);

  const fontClass =
    fontSize === 'large'
      ? 'text-[18px]'
      : fontSize === 'extra-large'
        ? 'text-[20px]'
        : 'text-[16px]';

  const contrastClass = highContrast ? 'contrast-125 saturate-110 font-medium' : '';

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className={`min-h-screen bg-[#edf2f6] font-sans text-on-surface antialiased ${fontClass} ${contrastClass}`}>
      <Sidebar />
      <div className="lg:pl-[240px] flex flex-col min-h-screen">
        <Topbar />
        <main className="flex-1 mt-[68px] w-full px-4 sm:px-6 lg:px-space-xl py-6 sm:py-space-lg">
          <Outlet />
        </main>
      </div>
      <ToastContainer />
      <SosModal />
      <MedicationReminderModal />
      <AuraAssistant />
    </div>
  );
};

