import React, { useEffect, useId, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { AlertCircle } from 'lucide-react';
import { Sheet } from './Sheet';

export interface ConfirmResult {
  ok: boolean;
  message?: string;
}

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  children: React.ReactNode;
  confirmLabel: string;
  cancelLabel: string;
  busyLabel: string;
  icon?: React.ReactNode;
  tone?: 'primary' | 'danger';
  onConfirm: () => Promise<ConfirmResult>;
  onClose: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  open,
  title,
  children,
  confirmLabel,
  cancelLabel,
  busyLabel,
  icon,
  tone = 'primary',
  onConfirm,
  onClose,
}) => {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const cancelRef = useRef<HTMLButtonElement | null>(null);
  const bodyId = useId();

  useEffect(() => {
    if (open) {
      setBusy(false);
      setError(null);
    }
  }, [open]);

  const handleConfirm = async () => {
    setBusy(true);
    setError(null);
    const result = await onConfirm();
    setBusy(false);
    if (result.ok) onClose();
    else setError(result.message ?? null);
  };

  const danger = tone === 'danger';

  return (
    <Sheet
      open={open}
      onClose={onClose}
      role="alertdialog"
      title={title}
      closeLabel={cancelLabel}
      locked={busy}
      initialFocus={cancelRef}
      describedBy={bodyId}
      icon={
        icon && (
          <div
            className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${
              danger ? 'bg-[#A81E2B]/10 text-[#A81E2B]' : 'bg-[#11342A]/10 text-[#11342A]'
            }`}
          >
            {icon}
          </div>
        )
      }
    >
      <div id={bodyId} className="space-y-3 text-sm text-[#56635E] leading-relaxed">
        {children}
      </div>

      <AnimatePresence initial={false}>
        {error && (
          <motion.div
            key="error"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto', x: [0, -6, 6, -3, 3, 0] }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.3 }}
            className="overflow-hidden"
          >
            <div
              className="mt-4 p-3 rounded-xl bg-[#A81E2B]/5 border border-[#A81E2B]/25 flex items-start gap-2 text-sm text-[#A81E2B]"
              role="alert"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="mt-6 grid grid-cols-1 sm:flex sm:justify-end gap-2">
        <button
          type="button"
          onClick={handleConfirm}
          disabled={busy}
          aria-busy={busy}
          className={`sm:order-2 min-h-[48px] sm:min-h-[44px] px-5 py-2 rounded-xl text-white text-sm font-semibold disabled:opacity-60 active:scale-[0.98] transition cursor-pointer inline-flex items-center justify-center gap-2 ${
            danger ? 'bg-[#A81E2B] hover:bg-[#8E1722]' : 'bg-[#11342A] hover:bg-[#1B4B3D]'
          }`}
        >
          {busy && <span className="w-4 h-4 rounded-full border-2 border-white/40 border-t-white animate-spin" />}
          {busy ? busyLabel : confirmLabel}
        </button>
        <button
          ref={cancelRef}
          type="button"
          onClick={onClose}
          disabled={busy}
          className="sm:order-1 min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl border border-[#E3DFD6] text-sm font-medium text-[#15221D] hover:bg-[#F7F5F0] disabled:opacity-50 active:scale-[0.98] transition cursor-pointer"
        >
          {cancelLabel}
        </button>
      </div>
    </Sheet>
  );
};
