import React, { useState, useEffect } from 'react';
import { useAppStore } from '../../store';
import { emergencyService } from '../../services/emergency.service';
import { AlertCircle, Phone, X, ShieldAlert, CheckCircle2 } from 'lucide-react';

export const SosModal: React.FC = () => {
  const { isSosModalOpen, closeSosModal, addToast, user } = useAppStore();
  const [countdown, setCountdown] = useState<number>(5);
  const [isCounting, setIsCounting] = useState<boolean>(false);
  const [dispatched, setDispatched] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  useEffect(() => {
    if (isSosModalOpen) {
      setCountdown(5);
      setIsCounting(true);
      setDispatched(false);
    } else {
      setIsCounting(false);
    }
  }, [isSosModalOpen]);

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (isCounting && countdown > 0) {
      timer = setTimeout(() => {
        setCountdown((prev) => prev - 1);
      }, 1000);
    } else if (isCounting && countdown === 0 && !dispatched) {
      handleConfirmDispatch();
    }
    return () => clearTimeout(timer);
  }, [isCounting, countdown, dispatched]);

  const handleConfirmDispatch = async () => {
    setIsCounting(false);
    setIsSubmitting(true);
    try {
      await emergencyService.triggerSOS('Elder emergency trigger from senior portal topbar action');
      setDispatched(true);
      addToast({
        type: 'warning',
        title: 'Emergency Assistance Triggered',
        message: 'Family contacts notified by email alert. Ambulance lines available for direct dial.',
        duration: 8000,
      });
    } catch {
      addToast({
        type: 'error',
        title: 'Emergency Dispatch Notice',
        message: 'Could not send automated alerts. Please dial 102 or 112 directly.',
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCancelCountdown = () => {
    setIsCounting(false);
    closeSosModal();
  };

  if (!isSosModalOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="sos-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-xs animate-in fade-in duration-150"
    >
      <div className="bg-white rounded-2xl max-w-lg w-full border-2 border-error p-6 sm:p-8 shadow-2xl flex flex-col gap-5 text-on-surface">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-error-container text-error flex items-center justify-center shrink-0">
              <ShieldAlert className="w-7 h-7" />
            </div>
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-error">Critical Action</span>
              <h2 id="sos-dialog-title" className="text-xl sm:text-2xl font-bold text-on-surface">
                {dispatched ? 'Emergency Dispatched' : 'Confirm Emergency SOS'}
              </h2>
            </div>
          </div>
          <button
            onClick={closeSosModal}
            className="p-2 rounded-lg text-secondary hover:bg-slate-100 transition-colors"
            aria-label="Close dialog"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {!dispatched ? (
          <>
            <div className="p-4 rounded-xl bg-[#FCEEEE] border border-[#A83B3B]/20 text-[#A83B3B] text-sm leading-relaxed">
              <p className="font-semibold">
                This will immediately broadcast an urgent emergency alert to your primary caregiver{' '}
                <strong>{user.primaryCaregiver?.name || 'Caregiver Example'}</strong> and log the incident in your medical history.
              </p>
            </div>

            {isCounting && (
              <div className="flex flex-col items-center justify-center py-4 bg-slate-50 rounded-xl border border-slate-200">
                <span className="text-xs font-semibold text-secondary uppercase tracking-wider">
                  Auto-dispatching in
                </span>
                <span className="text-5xl font-extrabold text-error mt-1">{countdown}s</span>
                <span className="text-xs text-secondary mt-1">Click Cancel if triggered accidentally</span>
              </div>
            )}

            <div className="flex flex-col sm:flex-row items-center gap-3 pt-2">
              <button
                type="button"
                onClick={handleConfirmDispatch}
                disabled={isSubmitting}
                className="w-full sm:flex-1 min-h-[50px] px-6 rounded-xl bg-error hover:bg-[#93000a] text-white font-bold text-base transition-colors flex items-center justify-center gap-2 shadow-md"
              >
                <AlertCircle className="w-5 h-5" />
                <span>{isSubmitting ? 'Dispatching...' : 'Dispatch SOS Now'}</span>
              </button>
              <button
                type="button"
                onClick={handleCancelCountdown}
                className="w-full sm:w-auto min-h-[50px] px-6 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 font-semibold text-base transition-colors"
              >
                Cancel
              </button>
            </div>
          </>
        ) : (
          <>
            <div className="p-4 rounded-xl bg-[#EBF4EF] border border-[#3B8664]/30 text-[#126545] flex items-start gap-3">
              <CheckCircle2 className="w-6 h-6 text-[#3B8664] shrink-0 mt-0.5" />
              <div className="text-sm">
                <p className="font-bold">Emergency alert broadcast to primary contacts.</p>
                <p className="mt-1 opacity-90">
                  Status: <strong>Active & Awaiting Caregiver Confirmation</strong>. If you require immediate clinical help, dial the medical lines below.
                </p>
              </div>
            </div>

            <div className="flex flex-col gap-2.5">
              <span className="text-xs font-bold uppercase tracking-wider text-secondary">
                Direct Emergency Call Lines
              </span>
              <a
                href="tel:102"
                className="min-h-[50px] px-4 rounded-xl bg-primary text-white font-bold flex items-center justify-between hover:bg-primary-container transition-colors"
              >
                <div className="flex items-center gap-3">
                  <Phone className="w-5 h-5" />
                  <span>Call Ambulance (102 / 112)</span>
                </div>
                <span className="text-xs bg-white/20 px-2 py-0.5 rounded">Toll-Free</span>
              </a>

              {user.primaryCaregiver?.phone && (
                <a
                  href={`tel:${user.primaryCaregiver.phone}`}
                  className="min-h-[50px] px-4 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-900 font-semibold flex items-center justify-between transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <Phone className="w-5 h-5 text-primary" />
                    <span>Call {user.primaryCaregiver.name} ({user.primaryCaregiver.relationship})</span>
                  </div>
                  <span className="text-xs text-secondary">{user.primaryCaregiver.phone}</span>
                </a>
              )}
            </div>

            <button
              type="button"
              onClick={closeSosModal}
              className="w-full min-h-[46px] rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-sm transition-colors mt-2"
            >
              Close Window
            </button>
          </>
        )}
      </div>
    </div>
  );
};

