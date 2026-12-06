import React, { useState } from 'react';
import {
  AlertCircle,
  Check,
  ExternalLink,
  Gift,
  Lock,
  MessageSquare,
  PackageCheck,
  Sparkles,
  Users,
} from 'lucide-react';
import { motion } from 'motion/react';
import { useExchange } from '../context/ExchangeContext';
import { formatDateLocalized, formatMoney } from '../i18n/translations';
import { WorkspaceTab } from '../types';
import { daysBetweenISO, getTodayISO } from '../utils/helpers';
import { Avatar } from './Avatar';

interface OverviewTabProps {
  onNavigateTab: (tab: WorkspaceTab) => void;
  onOpenChatMode: (mode: 'toRecipient' | 'fromGiver') => void;
}

export const OverviewTab: React.FC<OverviewTabProps> = ({
  onNavigateTab,
  onOpenChatMode,
}) => {
  const {
    language,
    t,
    currentUser,
    activeGroup,
    assignment,
    progress,
    revealedPairs,
    recipientWishlist,
    runDraw,
    setGiftPurchased,
    setGiftReceived,
    voteToReveal,
  } = useExchange();

  const [drawError, setDrawError] = useState<string | null>(null);
  const [drawBusy, setDrawBusy] = useState(false);

  if (!activeGroup || !currentUser) return null;

  const isOrganizer = activeGroup.isOrganizer;
  const today = getTodayISO();
  const daysToDelivery = daysBetweenISO(today, activeGroup.deliveryDate);
  const isDeliveryDayOrLater = daysToDelivery <= 0;
  const isOpen = activeGroup.status === 'open' || activeGroup.status === 'drawing';
  const isClosed = activeGroup.status === 'closed';
  const isRevealed = activeGroup.status === 'revealed' || isClosed;

  const myGivingAssignment = assignment?.giving ?? null;
  const myReceivingAssignment = assignment?.receiving ?? null;
  const myRecipient = myGivingAssignment?.recipient ?? null;
  const mySecretGiver = myReceivingAssignment?.giver ?? null;

  const totalCount = progress?.total ?? activeGroup.memberCount;
  const purchasedCount = progress?.purchased ?? 0;
  const receivedCount = progress?.received ?? 0;
  const wishReadyCount = activeGroup.members.filter((m) => m.hasWishlist).length;
  const memberCount = activeGroup.memberCount;

  const handleStartDraw = async () => {
    setDrawBusy(true);
    const res = await runDraw();
    setDrawBusy(false);
    setDrawError(res.ok ? null : res.message ?? t('raffleErrorConflict'));
  };

  const hasVotedReveal = progress?.hasVoted ?? false;

  return (
    <div className="space-y-4 sm:space-y-6 stagger">
      <section className="bg-white border border-[#E3DFD6] rounded-2xl p-5 sm:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2 text-xs text-[#56635E]">
              <span>
                {isOrganizer ? t('organizerBadge') : t('participantBadge')}
              </span>
              <span aria-hidden="true">·</span>
              <span>
                {activeGroup.status === 'open'
                  ? t('statusOpen')
                  : activeGroup.status === 'drawing'
                  ? t('statusDrawing')
                  : activeGroup.status === 'drawn'
                  ? t('statusDrawn')
                  : activeGroup.status === 'closed'
                  ? t('statusClosed')
                  : t('statusRevealed')}
              </span>
              <span aria-hidden="true">·</span>
              <span className="font-mono tabular-nums">
                {daysToDelivery > 0
                  ? `${daysToDelivery} ${t('daysUntilDelivery')}`
                  : daysToDelivery === 0
                  ? t('deliveryToday')
                  : t('deliveryPassed')}
              </span>
            </div>

            <h1 className="font-display text-[1.6rem] leading-tight sm:text-3xl font-semibold text-[#15221D] text-balance">
              {isOpen
                ? t('heroOpenHeadline')
                : activeGroup.status === 'drawn'
                ? t('heroDrawnHeadline')
                : activeGroup.status === 'closed'
                ? t('heroClosedHeadline')
                : t('heroRevealedHeadline')}
            </h1>
            <p className="text-sm sm:text-base text-[#56635E] leading-relaxed">
              {isOpen
                ? t('heroOpenSub')
                : activeGroup.status === 'drawn'
                ? t('heroDrawnSub')
                : activeGroup.status === 'closed'
                ? t('heroClosedSub')
                : t('heroRevealedSub')}
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-2 gap-x-4 gap-y-3 shrink-0 border-t lg:border-t-0 lg:border-l border-[#E3DFD6] pt-4 lg:pt-0 lg:pl-6">
            <div>
              <p className="text-xs text-[#56635E]">{t('budgetMeta')}</p>
              <p className="text-sm font-semibold font-mono tabular-nums text-[#15221D] mt-0.5">
                {formatMoney(activeGroup.budget, activeGroup.currency, language)}
              </p>
            </div>
            <div>
              <p className="text-xs text-[#56635E]">{t('participantsCount')}</p>
              <p className="text-sm font-semibold font-mono tabular-nums text-[#15221D] mt-0.5">
                {memberCount}
              </p>
            </div>
            <div>
              <p className="text-xs text-[#56635E]">{t('drawDateMeta')}</p>
              <p className="text-sm font-semibold font-mono tabular-nums text-[#15221D] mt-0.5">
                {formatDateLocalized(activeGroup.drawDate, language)}
              </p>
            </div>
            <div>
              <p className="text-xs text-[#56635E]">{t('deliveryDateMeta')}</p>
              <p className="text-sm font-semibold font-mono tabular-nums text-[#15221D] mt-0.5">
                {formatDateLocalized(activeGroup.deliveryDate, language)}
              </p>
            </div>
          </div>
        </div>
      </section>

      {isOpen && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-6">
          <div className="lg:col-span-7 bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 flex flex-col justify-between gap-5">
            <div className="space-y-2">
              <h2 className="font-display text-xl font-semibold text-[#15221D]">
                {t('waitingDrawCardTitle')}
              </h2>
              <p className="text-sm text-[#56635E] leading-relaxed">
                {t('waitingDrawCardBody')}
              </p>
              <p className="text-xs text-[#56635E] font-mono tabular-nums pt-1">
                {t('autoDrawNote')} {formatDateLocalized(activeGroup.drawDate, language)}
              </p>
            </div>

            {drawError && (
              <div
                className="p-4 rounded-xl bg-[#A81E2B]/5 border border-[#A81E2B]/25 flex items-start gap-3 text-sm text-[#A81E2B]"
                role="alert"
              >
                <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
                <span>{drawError}</span>
              </div>
            )}

            <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-stretch sm:items-center gap-2 sm:gap-3">
              {isOrganizer && (
                <button
                  type="button"
                  onClick={handleStartDraw}
                  disabled={drawBusy || activeGroup.status === 'drawing'}
                  className="col-span-2 disabled:opacity-50 min-h-[48px] sm:min-h-[44px] px-5 py-2.5 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-sm font-semibold flex items-center justify-center gap-2 transition active:scale-[0.98] cursor-pointer"
                >
                  <Sparkles className="w-4 h-4" />
                  <span>{t('startDrawBtn')}</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => onNavigateTab('wishlist')}
                className="min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2.5 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] text-sm font-medium text-[#15221D] transition active:scale-[0.98] cursor-pointer"
              >
                {t('navWishlist')}
              </button>
              <button
                type="button"
                onClick={() => onNavigateTab('group')}
                className="min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2.5 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] text-sm font-medium text-[#15221D] transition active:scale-[0.98] cursor-pointer"
              >
                {t('navGroup')}
              </button>
            </div>
          </div>

          <div className="lg:col-span-5 bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
            <h3 className="text-base font-semibold text-[#15221D]">
              {t('wishReadyStat')}
            </h3>
            <div className="flex items-baseline justify-between">
              <span className="text-3xl font-semibold font-mono tabular-nums text-[#11342A]">
                {wishReadyCount} / {memberCount}
              </span>
              <span className="text-xs text-[#56635E]">
                {t('participantsCount')}
              </span>
            </div>
            <div className="h-2 rounded-full bg-[#F7F5F0] overflow-hidden">
              <motion.div
                className="h-full bg-[#11342A] rounded-full"
                initial={{ width: 0 }}
                animate={{ width: `${memberCount ? Math.round((wishReadyCount / memberCount) * 100) : 0}%` }}
                transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }}
              />
            </div>
          </div>
        </div>
      )}

      {!isOpen && myRecipient && myGivingAssignment && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-6 items-start">
          <section className="lg:col-span-7 bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-5 border-b border-[#E3DFD6]">
              <div className="flex items-center gap-4">
                <Avatar src={myRecipient.avatarUrl ?? undefined} name={myRecipient.name} size="lg" className="animate-pop" />
                <div className="min-w-0">
                  <p className="text-xs font-medium text-[#56635E]">
                    {t('yourRecipientTitle')}
                  </p>
                  <h2 className="font-display text-xl sm:text-2xl font-semibold text-[#15221D] break-words">
                    {myRecipient.name}
                  </h2>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-stretch sm:items-center gap-2 sm:gap-2.5">
                <button
                  type="button"
                  onClick={() => setGiftPurchased(!myGivingAssignment.giftPurchased)}
                  disabled={isClosed}
                  className={`min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 transition active:scale-[0.97] cursor-pointer disabled:cursor-default ${
                    myGivingAssignment.giftPurchased
                      ? 'bg-[#11342A] text-white'
                      : 'border border-[#E3DFD6] bg-[#F7F5F0] text-[#15221D] hover:border-[#11342A]'
                  }`}
                >
                  {myGivingAssignment.giftPurchased ? (
                    <Check key="done" className="w-4 h-4 shrink-0 animate-pop" />
                  ) : (
                    <Gift key="todo" className="w-4 h-4 shrink-0" />
                  )}
                  <span>
                    {myGivingAssignment.giftPurchased
                      ? t('giftPurchasedDone')
                      : t('giftPurchasedLabel')}
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => onOpenChatMode('toRecipient')}
                  className="min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] text-sm font-medium text-[#15221D] flex items-center justify-center gap-2 transition active:scale-[0.97] cursor-pointer"
                >
                  <MessageSquare className="w-4 h-4" />
                  <span>{t('navChat')}</span>
                </button>
              </div>
            </div>

            <div className="space-y-4">
              <h3 className="text-base font-semibold text-[#15221D]">
                {t('recipientWishTitle')}
              </h3>

              {recipientWishlist && recipientWishlist.items.length > 0 ? (
                <div className="divide-y divide-[#E3DFD6] border-t border-b border-[#E3DFD6]">
                  {recipientWishlist.items.map((item) => (
                    <div key={item.id} className="py-3.5 flex items-start justify-between gap-3 sm:gap-4">
                      <div className="space-y-1 min-w-0">
                        <p className="text-sm font-semibold text-[#15221D] break-words">
                          {item.name}
                        </p>
                        {item.comment && (
                          <p className="text-xs text-[#56635E] leading-relaxed">
                            {item.comment}
                          </p>
                        )}
                      </div>
                      {item.link && (
                        <a
                          href={item.link}
                          target="_blank"
                          rel="noopener noreferrer"
                          aria-label={t('openLink')}
                          className="min-h-[40px] min-w-[40px] justify-center px-3 py-1.5 rounded-lg border border-[#E3DFD6] hover:bg-[#F7F5F0] text-xs font-medium text-[#11342A] flex items-center gap-1.5 shrink-0 whitespace-nowrap"
                        >
                          <span className="hidden min-[380px]:inline">{t('openLink')}</span>
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-[#56635E] py-3">
                  {t('recipientNoWish')}
                </p>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                <div className="p-4 rounded-xl bg-[#F7F5F0] border border-[#E3DFD6]">
                  <p className="text-xs font-medium text-[#56635E]">
                    {t('sizesLabel')}
                  </p>
                  <p className="text-sm text-[#15221D] mt-1">
                    {recipientWishlist?.sizes?.trim() || t('noRestrictions')}
                  </p>
                </div>
                <div className="p-4 rounded-xl bg-[#F7F5F0] border border-[#E3DFD6]">
                  <p className="text-xs font-medium text-[#A81E2B]">
                    {t('doNotGiveLabel')}
                  </p>
                  <p className="text-sm text-[#15221D] mt-1">
                    {recipientWishlist?.doNotGive?.trim() || t('noRestrictions')}
                  </p>
                </div>
              </div>
            </div>
          </section>

          <div className="lg:col-span-5 space-y-4 sm:space-y-6 stagger">
            {myReceivingAssignment && (
              <section className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-display text-lg font-semibold text-[#15221D]">
                      {t('myIncomingGiftTitle')}
                    </h3>
                    <p className="text-xs text-[#56635E] mt-1 leading-relaxed">
                      {mySecretGiver
                        ? `${t('secretGiverLabel')}: ${mySecretGiver.name}`
                        : t('myIncomingHint')}
                    </p>
                  </div>
                  <PackageCheck className="w-5 h-5 text-[#11342A] shrink-0" />
                </div>

                <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-stretch sm:items-center gap-2 sm:gap-2.5 pt-1">
                  <button
                    type="button"
                    onClick={() => setGiftReceived(!myReceivingAssignment.giftReceived)}
                    disabled={isClosed}
                    className={`min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 transition active:scale-[0.97] cursor-pointer disabled:cursor-default ${
                      myReceivingAssignment.giftReceived
                        ? 'bg-[#11342A] text-white'
                        : 'border border-[#E3DFD6] bg-[#F7F5F0] text-[#15221D] hover:border-[#11342A]'
                    }`}
                  >
                    <Check key={String(myReceivingAssignment.giftReceived)} className="w-4 h-4 shrink-0 animate-pop" />
                    <span>
                      {myReceivingAssignment.giftReceived
                        ? t('giftReceivedDone')
                        : t('giftReceivedLabel')}
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => onOpenChatMode('fromGiver')}
                    className="min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] text-sm font-medium text-[#15221D] flex items-center justify-center gap-2 transition active:scale-[0.97] cursor-pointer"
                  >
                    <MessageSquare className="w-4 h-4" />
                    <span>{t('chatFromGiverTab')}</span>
                  </button>
                </div>
              </section>
            )}

            {isOrganizer && (
              <section className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-display text-lg font-semibold text-[#15221D]">
                      {t('organizerProgressTitle')}
                    </h3>
                    <p className="text-xs text-[#56635E] mt-1 leading-relaxed">
                      {t('organizerProgressNote')}
                    </p>
                  </div>
                  <Users className="w-5 h-5 text-[#11342A] shrink-0" />
                </div>

                <div className="space-y-3 pt-1">
                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-[#56635E]">{t('purchasedStat')}</span>
                      <span className="font-mono tabular-nums font-semibold text-[#15221D]">
                        {purchasedCount} / {totalCount}
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-[#F7F5F0] overflow-hidden">
                      <motion.div
                        className="h-full bg-[#B07D2B] rounded-full"
                        initial={{ width: 0 }}
                        animate={{ width: `${totalCount ? Math.round((purchasedCount / totalCount) * 100) : 0}%` }}
                        transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }}
                      />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-[#56635E]">{t('receivedStat')}</span>
                      <span className="font-mono tabular-nums font-semibold text-[#15221D]">
                        {receivedCount} / {totalCount}
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-[#F7F5F0] overflow-hidden">
                      <motion.div
                        className="h-full bg-[#11342A] rounded-full"
                        initial={{ width: 0 }}
                        animate={{ width: `${totalCount ? Math.round((receivedCount / totalCount) * 100) : 0}%` }}
                        transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }}
                      />
                    </div>
                  </div>
                </div>
              </section>
            )}

            {activeGroup.status === 'drawn' && (
              <section className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-display text-lg font-semibold text-[#15221D]">
                      {t('revealSectionTitle')}
                    </h3>
                    <p className="text-xs text-[#56635E] mt-1 leading-relaxed">
                      {isDeliveryDayOrLater
                        ? t('revealReadyNote')
                        : `${t('revealLockedNote')} (${formatDateLocalized(
                            activeGroup.deliveryDate,
                            language
                          )})`}
                    </p>
                  </div>
                  {!isDeliveryDayOrLater && (
                    <Lock className="w-5 h-5 text-[#56635E] shrink-0" />
                  )}
                </div>

                {activeGroup.status === 'drawn' && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-3">
                      <button
                        type="button"
                        disabled={hasVotedReveal}
                        onClick={() => voteToReveal()}
                        className={`w-full sm:w-auto min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl text-sm font-semibold transition active:scale-[0.98] cursor-pointer ${
                          hasVotedReveal
                            ? 'bg-[#F7F5F0] text-[#56635E] border border-[#E3DFD6] cursor-default'
                            : 'bg-[#11342A] hover:bg-[#1B4B3D] text-white'
                        }`}
                      >
                        {hasVotedReveal ? t('revealVotedText') : t('revealVoteBtn')}
                      </button>

                    </div>
                    <p className="text-xs text-[#56635E] font-mono tabular-nums">
                      {progress?.revealVotes ?? 0} / {progress?.revealVotesNeeded ?? totalCount}{' '}
                      {t('revealVotesCount')}
                    </p>
                    {progress?.revealScheduled && (
                      <p className="text-xs text-[#11342A]">{t('revealScheduledNote')}</p>
                    )}
                  </div>
                )}
              </section>
            )}
          </div>
        </div>
      )}

      {isRevealed && (
        <section className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
          <h2 className="font-display text-xl font-semibold text-[#15221D]">
            {t('revealTableTitle')}
          </h2>

          <ul className="sm:hidden divide-y divide-[#E3DFD6] border-t border-b border-[#E3DFD6]">
            {(revealedPairs ?? []).map((a) => (
              <li key={a.giver.id} className="py-3 space-y-2">
                <div className="flex items-center gap-2 min-w-0">
                  <Avatar src={a.giver.avatarUrl ?? undefined} name={a.giver.name} size="sm" />
                  <span className="text-sm font-medium text-[#15221D] truncate">{a.giver.name}</span>
                  <Gift className="w-4 h-4 text-[#A81E2B] shrink-0 mx-0.5" aria-label="→" />
                  <Avatar src={a.recipient.avatarUrl ?? undefined} name={a.recipient.name} size="sm" />
                  <span className="text-sm font-medium text-[#15221D] truncate">{a.recipient.name}</span>
                </div>
                <p className="text-xs text-[#56635E] pl-10">
                  {a.giftReceived
                    ? t('giftReceivedDone')
                    : a.giftPurchased
                    ? t('giftPurchasedDone')
                    : t('statusDrawn')}
                </p>
              </li>
            ))}
          </ul>

          <div className="hidden sm:block overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[#E3DFD6] text-xs font-medium text-[#56635E]">
                  <th className="py-3 pr-4">{t('giverCol')}</th>
                  <th className="py-3 pr-4">{t('recipientCol')}</th>
                  <th className="py-3 text-right">{t('statusCol')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E3DFD6]">
                {(revealedPairs ?? []).map((a) => {
                  const { giver, recipient } = a;
                  return (
                    <tr key={giver.id} className="text-sm">
                      <td className="py-3 pr-4">
                        <div className="flex items-center gap-2.5">
                          <Avatar src={giver.avatarUrl ?? undefined} name={giver?.name ?? '?'} size="sm" />
                          <span className="font-medium text-[#15221D]">{giver?.name}</span>
                        </div>
                      </td>
                      <td className="py-3 pr-4">
                        <div className="flex items-center gap-2.5">
                          <Avatar
                            src={recipient.avatarUrl ?? undefined}
                            name={recipient?.name ?? '?'}
                            size="sm"
                          />
                          <span className="font-medium text-[#15221D]">{recipient?.name}</span>
                        </div>
                      </td>
                      <td className="py-3 text-right text-xs text-[#56635E] whitespace-nowrap">
                        {a.giftReceived
                          ? t('giftReceivedDone')
                          : a.giftPurchased
                          ? t('giftPurchasedDone')
                          : t('statusDrawn')}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
};
