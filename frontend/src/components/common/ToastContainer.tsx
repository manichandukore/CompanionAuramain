import React from 'react';
import { createPortal } from 'react-dom';
import { useAppStore } from '../../store';
import { CheckCircle2, AlertTriangle, AlertCircle, Info, X } from 'lucide-react';

export const ToastContainer: React.FC = () => {
  const { toasts, removeToast } = useAppStore();

  if (toasts.length === 0 || typeof document === 'undefined') return null;

  return createPortal(
    <div
      aria-live="polite"
      className="fixed top-20 right-4 sm:right-6 z-[100] flex flex-col gap-2.5 max-w-sm sm:max-w-md w-full px-2 sm:px-0 pointer-events-none"
    >
      {toasts.map((toast) => {
        const isSuccess = toast.type === 'success';
        const isError = toast.type === 'error';
        const isWarning = toast.type === 'warning';

        return (
          <div
            key={toast.id}
            className={`pointer-events-auto rounded-xl p-4 shadow-lg border flex items-start gap-3 transition-all transform animate-in slide-in-from-bottom-3 duration-200 ${
              isSuccess
                ? 'bg-[#EBF4EF] border-[#3B8664]/30 text-[#126545]'
                : isError
                ? 'bg-[#FCEEEE] border-[#A83B3B]/30 text-[#BA1A1A]'
                : isWarning
                ? 'bg-[#FDF6EC] border-[#B87A28]/30 text-[#B87A28]'
                : 'bg-surface-container border-outline-variant/40 text-on-surface'
            }`}
          >
            <div className="shrink-0 mt-0.5">
              {isSuccess && <CheckCircle2 className="w-5 h-5 text-[#3B8664]" />}
              {isError && <AlertCircle className="w-5 h-5 text-[#A83B3B]" />}
              {isWarning && <AlertTriangle className="w-5 h-5 text-[#B87A28]" />}
              {!isSuccess && !isError && !isWarning && <Info className="w-5 h-5 text-primary" />}
            </div>

            <div className="flex-1 min-w-0">
              <h4 className="font-semibold text-sm leading-snug">{toast.title}</h4>
              {toast.message && <p className="text-xs mt-0.5 opacity-90 leading-relaxed">{toast.message}</p>}
            </div>

            <button
              onClick={() => removeToast(toast.id)}
              className="shrink-0 p-1 rounded-md hover:bg-black/5 text-current opacity-70 hover:opacity-100 transition-opacity"
              aria-label="Close notification"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>,
    document.body
  );
};

