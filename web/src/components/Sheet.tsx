import React, { useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { AnimatePresence, motion, useDragControls } from 'motion/react';
import { X } from 'lucide-react';
import { useIsPhone } from '../hooks/useMediaQuery';

interface SheetProps {
  open: boolean;
  onClose: () => void;
  title?: React.ReactNode;
  icon?: React.ReactNode;
  closeLabel: string;
  width?: string;
  role?: 'dialog' | 'alertdialog';
  locked?: boolean;
  initialFocus?: React.RefObject<HTMLElement | null>;
  describedBy?: string;
  children: React.ReactNode;
}

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

let openSheets = 0;

export const Sheet: React.FC<SheetProps> = ({
  open,
  onClose,
  title,
  icon,
  closeLabel,
  width = 'sm:max-w-md',
  role = 'dialog',
  locked = false,
  initialFocus,
  describedBy,
  children,
}) => {
  const isPhone = useIsPhone();
  const panelRef = useRef<HTMLDivElement | null>(null);
  const drag = useDragControls();
  const titleId = React.useId();
  const lockedRef = useRef(locked);
  lockedRef.current = locked;
  const closeRef = useRef(onClose);
  closeRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement as HTMLElement | null;
    openSheets += 1;
    document.body.style.overflow = 'hidden';
    const focusTimer = window.setTimeout(() => {
      const target =
        initialFocus?.current ??
        panelRef.current?.querySelector<HTMLElement>('input:not([type="hidden"]):not([type="file"]), select, textarea') ??
        panelRef.current;
      if (isPhone && target instanceof HTMLInputElement && !initialFocus) panelRef.current?.focus();
      else target?.focus({ preventScroll: true });
    }, 30);

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !lockedRef.current) {
        e.stopPropagation();
        closeRef.current();
      }
      if (e.key === 'Tab' && panelRef.current) {
        const items = Array.from(panelRef.current.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
          (el) => el.offsetParent !== null
        );
        if (!items.length) return;
        const first = items[0];
        const last = items[items.length - 1];
        if (e.shiftKey && (document.activeElement === first || document.activeElement === panelRef.current)) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener('keydown', onKey, true);
    return () => {
      window.clearTimeout(focusTimer);
      document.removeEventListener('keydown', onKey, true);
      openSheets -= 1;
      if (openSheets === 0) document.body.style.overflow = '';
      previous?.focus?.({ preventScroll: true });
    };
  }, [open]);

  const requestClose = () => {
    if (!locked) onClose();
  };

  return createPortal(
    <AnimatePresence>
      {open && (
        <motion.div
          key="sheet"
          className="fixed inset-0 z-[60] flex items-end sm:items-center justify-center sm:p-4"
          initial={{ opacity: 1 }}
          exit={{ opacity: 1 }}
        >
          <motion.div
            aria-hidden="true"
            className="absolute inset-0 bg-[#0D261F]/55 backdrop-blur-[2px]"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onMouseDown={requestClose}
          />
          <motion.div
            ref={panelRef}
            role={role}
            aria-modal="true"
            aria-labelledby={title ? titleId : undefined}
            aria-describedby={describedBy}
            tabIndex={-1}
            className={`relative w-full ${width} max-h-[92dvh] sm:max-h-[calc(100dvh-2rem)] flex flex-col bg-white border border-[#E3DFD6] rounded-t-3xl sm:rounded-2xl shadow-2xl outline-none`}
            initial={isPhone ? { y: '100%' } : { opacity: 0, scale: 0.96, y: 8 }}
            animate={isPhone ? { y: 0 } : { opacity: 1, scale: 1, y: 0 }}
            exit={isPhone ? { y: '100%' } : { opacity: 0, scale: 0.97, y: 6 }}
            transition={isPhone ? { type: 'spring', damping: 32, stiffness: 340 } : { duration: 0.18, ease: 'easeOut' }}
            drag={isPhone && !locked ? 'y' : false}
            dragListener={false}
            dragControls={drag}
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.6 }}
            onDragEnd={(_, info) => {
              if (info.offset.y > 110 || info.velocity.y > 600) requestClose();
            }}
          >
            <div
              className="sm:hidden pt-2.5 pb-1 flex justify-center touch-none cursor-grab"
              onPointerDown={(e) => !locked && drag.start(e)}
            >
              <span className="w-10 h-1.5 rounded-full bg-[#E3DFD6]" />
            </div>

            {title && (
              <div
                className="flex items-center gap-3 px-5 sm:px-6 pt-2 sm:pt-5 pb-3 sm:pb-4 border-b border-[#E3DFD6] touch-none sm:touch-auto"
                onPointerDown={(e) => {
                  if (isPhone && !locked && !(e.target as HTMLElement).closest('button')) drag.start(e);
                }}
              >
                {icon}
                <h2 id={titleId} className="flex-1 min-w-0 font-display text-xl font-semibold text-[#15221D]">
                  {title}
                </h2>
                <button
                  type="button"
                  onClick={requestClose}
                  disabled={locked}
                  className="min-h-[44px] min-w-[44px] -mr-2 flex items-center justify-center rounded-xl text-[#56635E] hover:bg-[#F7F5F0] active:scale-95 transition disabled:opacity-40 cursor-pointer"
                  aria-label={closeLabel}
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            )}

            <div className="flex-1 overflow-y-auto overscroll-contain px-5 sm:px-6 pt-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] sm:pb-6">
              {children}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body
  );
};
