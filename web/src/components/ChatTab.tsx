import React, { useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { Lock, Send } from 'lucide-react';
import { useExchange } from '../context/ExchangeContext';
import { useChat } from '../hooks/useChat';
import { Avatar } from './Avatar';

interface ChatTabProps {
  mode: 'toRecipient' | 'fromGiver';
  onChangeMode: (mode: 'toRecipient' | 'fromGiver') => void;
}

export const ChatTab: React.FC<ChatTabProps> = ({ mode, onChangeMode }) => {
  const { t, currentUser, activeGroup, assignment, showToast } = useExchange();

  const [draft, setDraft] = useState('');
  const listRef = useRef<HTMLDivElement | null>(null);
  const firstScroll = useRef(true);

  const pairId =
    mode === 'toRecipient' ? assignment?.giving?.pairId ?? null : assignment?.receiving?.pairId ?? null;
  const { messages, send } = useChat(pairId, showToast);

  useEffect(() => {
    firstScroll.current = true;
  }, [mode]);

  useEffect(() => {
    const el = listRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: firstScroll.current ? 'auto' : 'smooth' });
    if (messages.length) firstScroll.current = false;
  }, [messages.length, mode]);

  if (!activeGroup || !currentUser) return null;

  if (activeGroup.status === 'open' || activeGroup.status === 'drawing') {
    return (
      <div className="bg-white border border-[#E3DFD6] rounded-2xl p-6 sm:p-8 text-center max-w-xl mx-auto my-2 sm:my-6 space-y-3">
        <div className="animate-pop w-12 h-12 rounded-full bg-[#F7F5F0] border border-[#E3DFD6] flex items-center justify-center mx-auto text-[#11342A]">
          <Lock className="w-5 h-5" />
        </div>
        <h2 className="font-display text-xl font-semibold text-[#15221D]">
          {t('chatNotDrawnTitle')}
        </h2>
        <p className="text-sm text-[#56635E] leading-relaxed">
          {t('chatNotDrawnBody')}
        </p>
      </div>
    );
  }

  const recipientUser = assignment?.giving?.recipient ?? null;
  const revealedGiverUser = assignment?.receiving?.giver ?? null;

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text || !pairId) return;
    setDraft('');
    const ok = await send(text);
    if (!ok) setDraft(text);
  };

  return (
    <div className="bg-white border border-[#E3DFD6] rounded-2xl overflow-hidden flex flex-col h-[calc(100dvh-156px-env(safe-area-inset-top)-env(safe-area-inset-bottom))] sm:h-[calc(100dvh-164px-env(safe-area-inset-top)-env(safe-area-inset-bottom))] lg:h-[calc(100dvh-140px)] min-h-[360px] lg:max-h-[760px]">
      <div className="p-2.5 sm:p-4 border-b border-[#E3DFD6] bg-[#F7F5F0]/60 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 sm:gap-3">
        <div className="grid grid-cols-2 gap-1 p-1 bg-white border border-[#E3DFD6] rounded-xl w-full sm:w-auto" role="tablist">
          {(['toRecipient', 'fromGiver'] as const).map((m) => (
            <button
              key={m}
              type="button"
              role="tab"
              aria-selected={mode === m}
              onClick={() => onChangeMode(m)}
              className={`relative min-h-[40px] px-2 sm:px-3.5 py-2 rounded-lg text-xs sm:text-sm font-medium transition-colors cursor-pointer ${
                mode === m ? 'text-white' : 'text-[#56635E] hover:text-[#15221D]'
              }`}
            >
              {mode === m && (
                <motion.span
                  layoutId="chat-mode-pill"
                  className="absolute inset-0 rounded-lg bg-[#11342A]"
                  transition={{ type: 'spring', damping: 30, stiffness: 400 }}
                />
              )}
              <span className="relative">{m === 'toRecipient' ? t('chatToRecipientTab') : t('chatFromGiverTab')}</span>
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2.5 text-xs text-[#56635E] px-1 sm:px-0 min-w-0">
          {mode === 'toRecipient' && recipientUser ? (
            <>
              <Avatar src={recipientUser.avatarUrl ?? undefined} name={recipientUser.name} size="sm" />
              <span>
                {t('chatRecipientBanner', { name: recipientUser.name })}
              </span>
            </>
          ) : revealedGiverUser ? (
            <>
              <Avatar src={revealedGiverUser.avatarUrl ?? undefined} name={revealedGiverUser.name} size="sm" />
              <span>
                {t('chatGiverRevealedBanner', { name: revealedGiverUser.name })}
              </span>
            </>
          ) : (
            <span>{t('chatGiverBanner')}</span>
          )}
        </div>
      </div>

      <div ref={listRef} className="flex-1 overflow-y-auto overscroll-contain p-3 sm:p-5 space-y-3 sm:space-y-4 bg-[#F7F5F0]/30">
        {messages.length === 0 ? (
          <div className="animate-rise h-full flex items-center justify-center text-center max-w-sm mx-auto px-2">
            <p className="text-sm text-[#56635E] leading-relaxed">
              {mode === 'toRecipient'
                ? t('chatEmptyRecipient')
                : t('chatEmptyGiver')}
            </p>
          </div>
        ) : (
          <AnimatePresence initial={false}>
          {messages.map((m) => {
            const isMine = m.mine;
            const senderLabel = isMine
              ? t('youLabel')
              : m.senderRole === 'giver'
              ? revealedGiverUser?.name ?? t('secretGiverLabel')
              : recipientUser?.name ?? t('participantBadge');

            return (
              <motion.div
                key={m.id}
                initial={{ opacity: 0, y: 12, scale: 0.97 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                transition={{ type: 'spring', damping: 26, stiffness: 380 }}
                style={{ originX: isMine ? 1 : 0 }}
                className={`flex flex-col ${isMine ? 'items-end' : 'items-start'}`}
              >
                <span className="text-[11px] text-[#56635E] mb-1 px-1">
                  {senderLabel}
                </span>
                <div
                  className={`max-w-[85%] sm:max-w-[70%] px-3.5 sm:px-4 py-2.5 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap break-words ${
                    isMine
                      ? 'bg-[#11342A] text-[#F7F5F0] rounded-br-sm'
                      : 'bg-white border border-[#E3DFD6] text-[#15221D] rounded-bl-sm'
                  }`}
                >
                  {m.text}
                </div>
              </motion.div>
            );
          })}
          </AnimatePresence>
        )}
      </div>

      <form
        onSubmit={handleSend}
        className="p-2.5 sm:p-4 border-t border-[#E3DFD6] bg-white flex items-center gap-2 sm:gap-3"
      >
        <input
          type="text"
          enterKeyHint="send"
          autoComplete="off"
          aria-label={t('chatPlaceholder')}
          disabled={activeGroup.status === 'closed'}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={t('chatPlaceholder')}
          className="flex-1 min-w-0 min-h-[44px] px-4 py-2.5 rounded-full sm:rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/50 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
        />
        <button
          type="submit"
          disabled={!draft.trim() || !pairId || activeGroup.status === 'closed'}
          aria-label={t('sendBtn')}
          className="min-h-[44px] min-w-[44px] px-0 sm:px-5 py-2.5 rounded-full sm:rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] disabled:opacity-40 text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition active:scale-90 cursor-pointer shrink-0"
        >
          <Send className="w-4 h-4" />
          <span className="hidden sm:inline">{t('sendBtn')}</span>
        </button>
      </form>
    </div>
  );
};
