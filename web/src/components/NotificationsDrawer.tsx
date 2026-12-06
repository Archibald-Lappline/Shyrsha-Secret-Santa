import React, { useEffect } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { AlertTriangle, Archive, Bell, Calendar, Eye, MessageSquare, Sparkles, X } from 'lucide-react';
import { useExchange } from '../context/ExchangeContext';

interface NotificationsDrawerProps {
  open: boolean;
  onClose: () => void;
}

export const NotificationsDrawer: React.FC<NotificationsDrawerProps> = ({ open, onClose }) => {
  const {
    t,
    notifications,
    markAllNotificationsRead,
    markNotificationRead,
    pushPermission,
    requestPushPermission,
    setActiveGroupId,
  } = useExchange();

  useEffect(() => {
    if (!open) return;
    document.body.style.overflow = 'hidden';
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = '';
      document.removeEventListener('keydown', onKey);
    };
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
    <motion.div key="drawer" className="fixed inset-0 z-50 flex justify-end" initial={{ opacity: 1 }} exit={{ opacity: 1 }}>
      <motion.div
        aria-hidden="true"
        className="absolute inset-0 bg-[#0D261F]/45 backdrop-blur-[2px]"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2 }}
        onClick={onClose}
      />
      <motion.div
        role="dialog"
        aria-modal="true"
        aria-label={t('notificationsTitle')}
        className="relative w-full sm:max-w-md bg-white h-full border-l border-[#E3DFD6] flex flex-col shadow-2xl pt-[env(safe-area-inset-top)]"
        initial={{ x: '100%' }}
        animate={{ x: 0 }}
        exit={{ x: '100%' }}
        transition={{ type: 'spring', damping: 34, stiffness: 360 }}
        drag="x"
        dragConstraints={{ left: 0, right: 0 }}
        dragElastic={{ left: 0, right: 0.5 }}
        dragDirectionLock
        onDragEnd={(_, info) => {
          if (info.offset.x > 100 || info.velocity.x > 500) onClose();
        }}
      >
        <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-[#E3DFD6] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Bell className="w-5 h-5 text-[#11342A]" />
            <h2 className="font-display text-lg font-semibold text-[#15221D]">
              {t('notificationsTitle')}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-[#56635E] hover:bg-[#F7F5F0] cursor-pointer"
            aria-label={t('cancel')}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="px-4 sm:px-6 py-3 bg-[#F7F5F0] border-b border-[#E3DFD6] flex items-center justify-between gap-3">
          {pushPermission === 'granted' ? (
            <span className="text-xs font-medium text-[#11342A]">
              {t('pushEnabledLabel')}
            </span>
          ) : pushPermission === 'denied' ? (
            <span className="text-xs font-medium text-[#A81E2B]">
              {t('pushDeniedLabel')}
            </span>
          ) : pushPermission === 'default' ? (
            <button
              type="button"
              onClick={requestPushPermission}
              className="text-xs font-semibold text-[#11342A] underline underline-offset-4 hover:text-[#A81E2B] cursor-pointer"
            >
              {t('enablePushBtn')}
            </button>
          ) : (
            <span className="text-xs text-[#56635E]">{t('notificationsTitle')}</span>
          )}

          {notifications.some((n) => !n.read) && (
            <button
              type="button"
              onClick={markAllNotificationsRead}
              className="text-xs font-medium text-[#56635E] hover:text-[#15221D] cursor-pointer whitespace-nowrap"
            >
              {t('markAllRead')}
            </button>
          )}
        </div>

        <div className="flex-1 overflow-y-auto overscroll-contain divide-y divide-[#E3DFD6] pb-[env(safe-area-inset-bottom)]">
          {notifications.length === 0 ? (
            <div className="p-8 text-center text-sm text-[#56635E]">
              {t('noNotifications')}
            </div>
          ) : (
            notifications.map((n, i) => {
              const Icon =
                n.type === 'message'
                  ? MessageSquare
                  : n.type === 'delivery'
                  ? Calendar
                  : n.type === 'reveal'
                  ? Eye
                  : n.type === 'draw_failed'
                  ? AlertTriangle
                  : n.type === 'closed'
                  ? Archive
                  : Sparkles;
              return (
                <motion.button
                  key={n.id}
                  initial={{ opacity: 0, x: 24 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: Math.min(i, 8) * 0.035 + 0.1, duration: 0.25 }}
                  type="button"
                  onClick={() => {
                    markNotificationRead(n.id);
                    if (n.groupId) setActiveGroupId(n.groupId);
                    onClose();
                  }}
                  className={`w-full px-4 sm:px-6 py-4 text-left flex items-start gap-3.5 transition-colors cursor-pointer ${
                    n.read ? 'bg-white hover:bg-[#F7F5F0]/50' : 'bg-[#F7F5F0]/80 hover:bg-[#F7F5F0]'
                  }`}
                >
                  <div className="w-9 h-9 rounded-full bg-[#11342A]/10 text-[#11342A] flex items-center justify-center shrink-0 mt-0.5">
                    <Icon className="w-4 h-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-[#15221D]">
                        {n.title}
                      </p>
                      {!n.read && (
                        <span className="text-[11px] font-semibold text-[#A81E2B] shrink-0">
                          •
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-[#56635E] mt-1 leading-relaxed">
                      {n.body}
                    </p>
                  </div>
                </motion.button>
              );
            })
          )}
        </div>
      </motion.div>
    </motion.div>
      )}
    </AnimatePresence>
  );
};
