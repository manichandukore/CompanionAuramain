import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BellRing, Bot, Check, Clock, Pill, ExternalLink, AlarmClock, X } from 'lucide-react';
import { medicationService } from '../../services/medication.service';
import { auraBridge } from '../../services/auraBridge.service';
import { useAppStore } from '../../store';
import { useAuraStore } from '../../store/auraStore';
import { DueMedicationReminder } from '../../types';
import { playReminderChime, showBrowserMedicationNotification } from '../../utils/auraVoice';
import { hasAuthToken, USE_MOCK_API } from '../../services/api';

function formatTime12h(hhmm: string): string {
  const parts = hhmm.split(':');
  if (parts.length < 2) return hhmm;
  const h = Number(parts[0]);
  const m = Number(parts[1]);
  if (Number.isNaN(h) || Number.isNaN(m)) return hhmm;
  const suffix = h >= 12 ? 'PM' : 'AM';
  const hour12 = h % 12 || 12;
  return `${hour12}:${String(m).padStart(2, '0')} ${suffix}`;
}

export const MedicationReminderModal: React.FC = () => {
  const navigate = useNavigate();
  const { user, addToast } = useAppStore();
  const { openAura, sendMessage, setInputText } = useAuraStore();
  const isAuthenticated = Boolean(user?.id && (USE_MOCK_API || hasAuthToken()));

  const [dueQueue, setDueQueue] = useState<DueMedicationReminder[]>([]);
  const [snoozeMinutes, setSnoozeMinutes] = useState<number>(
    user?.preferences?.snoozeIntervalMinutes || 10
  );
  const [submitting, setSubmitting] = useState(false);

  const alertedKeysRef = useRef<Set<string>>(new Set());
  const dismissedKeysRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (user?.preferences?.snoozeIntervalMinutes) {
      setSnoozeMinutes(user.preferences.snoozeIntervalMinutes);
    }
  }, [user?.preferences?.snoozeIntervalMinutes]);

  const fetchDueReminders = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const items = await medicationService.getDueReminders();
      const filtered = items.filter((item) => {
        const key = `${item.doseId}:${item.doseDate}:${item.snoozeCount}`;
        return !dismissedKeysRef.current.has(key);
      });

      setDueQueue(filtered);

      for (const item of filtered) {
        const key = `${item.doseId}:${item.doseDate}:${item.snoozeCount}`;
        if (!alertedKeysRef.current.has(key)) {
          alertedKeysRef.current.add(key);
          if (user?.preferences?.soundNotificationsEnabled !== false) {
            playReminderChime();
          }
          if (user?.preferences?.browserNotificationsEnabled) {
            showBrowserMedicationNotification(
              item.medicationName,
              item.dosage,
              formatTime12h(item.scheduledTime)
            );
          }
        }
      }
    } catch {
      // Quietly ignore transient network failures while polling
    }
  }, [
    isAuthenticated,
    user?.preferences?.soundNotificationsEnabled,
    user?.preferences?.browserNotificationsEnabled,
  ]);

  useEffect(() => {
    if (!isAuthenticated) return;
    void fetchDueReminders();
    const interval = window.setInterval(() => {
      void fetchDueReminders();
    }, 25000);
    const unsubscribe = auraBridge.subscribeToDataChanges((event) => {
      if (event.entityType === 'medication' || event.entityType === 'dose' || event.entityType === 'health_record') {
        void fetchDueReminders();
      }
    });
    return () => {
      window.clearInterval(interval);
      unsubscribe();
    };
  }, [isAuthenticated, fetchDueReminders]);

  const activeReminder = dueQueue[0];
  if (!activeReminder) return null;

  const activeKey = `${activeReminder.doseId}:${activeReminder.doseDate}:${activeReminder.snoozeCount}`;

  const handleMarkTaken = async () => {
    setSubmitting(true);
    try {
      await medicationService.markDoseStatus(activeReminder.doseId, 'taken');
      dismissedKeysRef.current.add(activeKey);
      setDueQueue((prev) => prev.slice(1));
      auraBridge.notifyDataChanged('medication', 'taken');
      addToast({
        type: 'success',
        title: 'Medicine Marked Taken',
        message: `${activeReminder.medicationName} (${activeReminder.dosage}) has been recorded.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Update Failed',
        message: 'Could not mark this dose as taken right now.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleSnooze = async () => {
    setSubmitting(true);
    try {
      await medicationService.snoozeDose(activeReminder.doseId, snoozeMinutes);
      dismissedKeysRef.current.add(activeKey);
      setDueQueue((prev) => prev.slice(1));
      auraBridge.notifyDataChanged('medication', 'snoozed');
      addToast({
        type: 'info',
        title: 'Reminder Snoozed',
        message: `We will remind you again about ${activeReminder.medicationName} in ${snoozeMinutes} minutes.`,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Snooze Failed',
        message: 'Could not snooze this medication reminder.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleViewDetails = () => {
    dismissedKeysRef.current.add(activeKey);
    setDueQueue((prev) => prev.slice(1));
    navigate('/medications');
  };

  const handleAskAura = async () => {
    dismissedKeysRef.current.add(activeKey);
    setDueQueue((prev) => prev.slice(1));
    openAura();
    setInputText('');
    await sendMessage(
      `Tell me about my scheduled dose of ${activeReminder.medicationName} (${activeReminder.dosage}) at ${formatTime12h(activeReminder.scheduledTime)}.`
    );
  };

  const handleDismissForNow = () => {
    dismissedKeysRef.current.add(activeKey);
    setDueQueue((prev) => prev.slice(1));
  };

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="med-reminder-heading"
      className="fixed inset-0 z-50 bg-black/45 backdrop-blur-xs flex items-center justify-center p-4 print:hidden"
    >
      <div className="w-full max-w-lg bg-white rounded-3xl border-2 border-[#0F766E] shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Calm Header */}
        <div className="bg-[#E6F4F3] px-6 py-4 border-b border-[#BCE3DF] flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-[#0F766E] text-white flex items-center justify-center shrink-0">
              <BellRing className="w-6 h-6 animate-bounce" />
            </div>
            <div>
              <h2 id="med-reminder-heading" className="text-xl font-bold text-[#1A2B3C]">
                Time to Take Your Medicine
              </h2>
              <p className="text-xs font-semibold text-[#0F766E]">
                {activeReminder.isOverdue
                  ? `Scheduled ${activeReminder.minutesOverdue} min ago (${formatTime12h(activeReminder.scheduledTime)})`
                  : `Due at ${formatTime12h(activeReminder.scheduledTime)}`}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleDismissForNow}
            aria-label="Close reminder popup"
            className="min-h-[44px] min-w-[44px] rounded-xl flex items-center justify-center text-[#526274] hover:bg-white/80"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-5">
          <div className="p-4 rounded-2xl bg-[#F4F8FB] border border-[#DCE4EC] flex items-start gap-3.5">
            <div className="w-12 h-12 rounded-2xl bg-white border border-[#DCE4EC] text-[#0F766E] flex items-center justify-center shrink-0">
              <Pill className="w-6 h-6" />
            </div>
            <div className="space-y-1">
              <p className="text-xl font-bold text-[#1A2B3C]">{activeReminder.medicationName}</p>
              <p className="text-base font-semibold text-[#285F9C]">{activeReminder.dosage}</p>
              <div className="flex flex-wrap items-center gap-2 text-sm text-[#526274] pt-1">
                <span className="inline-flex items-center gap-1 font-medium">
                  <Clock className="w-4 h-4 text-[#0F766E]" />
                  {formatTime12h(activeReminder.scheduledTime)}
                </span>
                <span>•</span>
                <span className="capitalize font-medium">
                  {activeReminder.instructions.replace(/_/g, ' ')}
                </span>
              </div>
            </div>
          </div>

          {/* Primary Action Buttons (48px+ elderly-friendly touch targets) */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              type="button"
              disabled={submitting}
              onClick={handleMarkTaken}
              className="min-h-[52px] px-4 rounded-2xl bg-[#0F766E] hover:bg-[#0D625B] text-white font-bold text-base flex items-center justify-center gap-2 shadow-md transition-colors disabled:opacity-60"
            >
              <Check className="w-5 h-5" />
              <span>Mark as Taken</span>
            </button>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={submitting}
                onClick={handleSnooze}
                className="flex-1 min-h-[52px] px-3 rounded-2xl bg-[#FFF7ED] hover:bg-[#FFEDD5] text-[#9A3412] border border-[#FDBA74] font-bold text-base flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
              >
                <AlarmClock className="w-5 h-5" />
                <span>Snooze</span>
              </button>
              <select
                aria-label="Snooze duration in minutes"
                value={snoozeMinutes}
                onChange={(e) => setSnoozeMinutes(Number(e.target.value))}
                className="min-h-[52px] px-2.5 rounded-2xl bg-white border border-[#DCE4EC] text-sm font-bold text-[#1A2B3C]"
              >
                <option value={5}>5m</option>
                <option value={10}>10m</option>
                <option value={15}>15m</option>
                <option value={30}>30m</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
            <button
              type="button"
              onClick={handleViewDetails}
              className="min-h-[48px] px-4 rounded-2xl bg-white hover:bg-[#F2F6FA] text-[#1A2B3C] border border-[#DCE4EC] font-bold text-sm flex items-center justify-center gap-2 transition-colors"
            >
              <ExternalLink className="w-4 h-4 text-[#0F766E]" />
              <span>View Medicine Details</span>
            </button>

            <button
              type="button"
              onClick={() => void handleAskAura()}
              className="min-h-[48px] px-4 rounded-2xl bg-[#EBF2FA] hover:bg-[#DCE8F6] text-[#285F9C] border border-[#C6DAEE] font-bold text-sm flex items-center justify-center gap-2 transition-colors"
            >
              <Bot className="w-4 h-4" />
              <span>Ask Aura</span>
            </button>
          </div>

          {dueQueue.length > 1 && (
            <p className="text-center text-xs font-semibold text-[#526274]">
              +{dueQueue.length - 1} more scheduled reminder waiting
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
