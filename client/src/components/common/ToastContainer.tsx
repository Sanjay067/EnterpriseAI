import React from 'react';
import { ToastItem } from '../../types';

interface ToastContainerProps {
  toasts: ToastItem[];
}

export const ToastContainer: React.FC<ToastContainerProps> = ({ toasts }) => {
  if (!toasts || toasts.length === 0) return null;

  return (
    <div className="fixed bottom-5 right-5 z-[100] flex flex-col gap-2.5 max-w-sm w-full pointer-events-none">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-xl shadow-xl border backdrop-blur-md transition-all ${
            t.type === 'success'
              ? 'bg-slate-900/95 text-white border-teal-500/40 shadow-teal-500/10'
              : t.type === 'error'
              ? 'bg-slate-900/95 text-white border-red-500/40 shadow-red-500/10'
              : 'bg-slate-900/95 text-white border-slate-700/80 shadow-slate-900/20'
          }`}
        >
          {t.type === 'success' && (
            <span className="material-symbols-outlined text-[18px] text-teal-400 flex-shrink-0">
              check_circle
            </span>
          )}
          {t.type === 'error' && (
            <span className="material-symbols-outlined text-[18px] text-red-400 flex-shrink-0">
              error
            </span>
          )}
          {t.type === 'info' && (
            <span className="material-symbols-outlined text-[18px] text-teal-400 flex-shrink-0">
              info
            </span>
          )}
          <span className="text-xs font-medium leading-snug break-words flex-1">{t.message}</span>
        </div>
      ))}
    </div>
  );
};
