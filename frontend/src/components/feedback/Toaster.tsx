/**
 * Toast Notification System
 * Provides accessible toast notifications
 */

import { createContext, useContext, useState, useCallback, type ReactNode } from 'react';
import { clsx } from 'clsx';

interface Toast {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message?: string;
  duration?: number;
  action?: {
    label: string;
    onClick: () => void;
  };
}

interface ToastContextType {
  toast: (toast: Omit<Toast, 'id'>) => string;
  dismiss: (id: string) => void;
  dismissAll: () => void;
  success: (title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => string;
  error: (title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => string;
  warning: (title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => string;
  info: (title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => string;
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const addToast = useCallback((newToast: Omit<Toast, 'id'>) => {
    const id = Math.random().toString(36).substring(2, 9);
    const toastWithId = { ...newToast, id };
    setToasts((prev) => [...prev, toastWithId]);

    // Auto-dismiss
    const duration = newToast.duration ?? 5000;
    if (duration > 0) {
      setTimeout(() => {
        setToasts((prev) => prev.filter((t) => t.id !== id));
      }, duration);
    }

    return id;
  }, []);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const dismissAll = useCallback(() => {
    setToasts([]);
  }, []);

  const success = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => {
    return addToast({ type: 'success', title, message, ...options });
  }, [addToast]);

  const error = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => {
    return addToast({ type: 'error', title, message, ...options });
  }, [addToast]);

  const warning = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => {
    return addToast({ type: 'warning', title, message, ...options });
  }, [addToast]);

  const info = useCallback((title: string, message?: string, options?: Partial<Omit<Toast, 'id' | 'type' | 'title'>>) => {
    return addToast({ type: 'info', title, message, ...options });
  }, [addToast]);

  const value: ToastContextType = {
    toast: addToast,
    dismiss,
    dismissAll,
    success,
    error,
    warning,
    info,
  };

  return (
    <ToastContext.Provider value={value}>
      {children}
      <ToastContainer toasts={toasts} onDismiss={dismiss} />
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextType {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return context;
}

function ToastContainer({ toasts, onDismiss }: { toasts: Toast[]; onDismiss: (id: string) => void }) {
  if (toasts.length === 0) return null;

  return (
    <div
      className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm"
      role="region"
      aria-label="Notifications"
      aria-live="polite"
    >
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

function ToastItem({ toast, onDismiss }: { toast: Toast; onDismiss: (id: string) => void }) {
  const variantMap = {
    success: { bg: 'bg-light-success-container', text: 'text-light-on-success-container', icon: 'check_circle' },
    error: { bg: 'bg-light-error-container', text: 'text-light-on-error-container', icon: 'error' },
    warning: { bg: 'bg-light-warning-container', text: 'text-light-on-warning-container', icon: 'warning' },
    info: { bg: 'bg-light-primary-container', text: 'text-light-on-primary-container', icon: 'info' },
  };

  const { bg, text, icon } = variantMap[toast.type];

  return (
    <div
      className={clsx(
        'flex items-start gap-gutter-sm p-gutter-base rounded-lg border shadow-lg animate-slide-in',
        bg,
        text
      )}
      role="alert"
    >
      <span className="material-symbols-outlined text-[20px] flex-shrink-0 mt-0.5" aria-hidden="true">{icon}</span>
      <div className="flex-1 min-w-0">
        <p className="font-title text-title-sm">{toast.title}</p>
        {toast.message && <p className="font-body text-body-sm mt-gutter-xs opacity-90">{toast.message}</p>}
        {toast.action && (
          <button
            onClick={() => {
              toast.action?.onClick();
              onDismiss(toast.id);
            }}
            className="mt-gutter-sm font-label text-label-sm underline hover:no-underline"
          >
            {toast.action.label}
          </button>
        )}
      </div>
      <button
        onClick={() => onDismiss(toast.id)}
        className="flex-shrink-0 p-gutter-xs rounded hover:bg-black/10 transition-colors"
        aria-label="Dismiss notification"
      >
        <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
      </button>
    </div>
  );
}

// Export a simple toaster component for the app
export function Toaster() {
  // This is a placeholder - the actual Toaster is rendered by ToastProvider
  // In the App, we'll wrap everything with ToastProvider
  return null;
}