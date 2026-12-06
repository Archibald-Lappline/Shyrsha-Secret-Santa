import React, { useState } from 'react';
import { AlertCircle, Archive, Check, Copy, Eye, Link2, Plus, Share2, Sparkles, Trash2 } from 'lucide-react';
import { useExchange } from '../context/ExchangeContext';
import { formatDateLocalized } from '../i18n/translations';
import { ConfirmDialog } from './ConfirmDialog';
import { Avatar } from './Avatar';

export const GroupSettingsTab: React.FC = () => {
  const {
    t,
    language,
    currentUser,
    activeGroup,
    progress,
    addExceptionPair,
    removeExceptionPair,
    runDraw,
    revealNow,
    closeGroup,
  } = useExchange();

  const [copiedField, setCopiedField] = useState<'code' | 'link' | null>(null);
  const [personA, setPersonA] = useState('');
  const [personB, setPersonB] = useState('');
  const [drawError, setDrawError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [dialog, setDialog] = useState<'reveal' | 'close' | null>(null);

  if (!activeGroup || !currentUser) return null;

  const isOrganizer = activeGroup.isOrganizer;
  const participants = activeGroup.members;
  const memberName = (id: string) => participants.find((p) => p.id === id)?.name ?? '?';

  const inviteUrl =
    typeof window !== 'undefined'
      ? `${window.location.origin}${window.location.pathname}?invite=${activeGroup.inviteCode}`
      : `?invite=${activeGroup.inviteCode}`;

  const handleCopy = async (kind: 'code' | 'link', text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedField(kind);
      window.setTimeout(() => setCopiedField(null), 2000);
    } catch {
      return;
    }
  };

  const handleAddException = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!personA || !personB || personA === personB) return;
    setBusy(true);
    const res = await addExceptionPair(personA, personB);
    setBusy(false);
    if (res.ok) {
      setPersonA('');
      setPersonB('');
      setDrawError(null);
    }
  };

  const handleRunDraw = async () => {
    setBusy(true);
    const res = await runDraw();
    setBusy(false);
    setDrawError(res.ok ? null : res.message ?? t('raffleErrorConflict'));
  };

  const canShare = typeof navigator !== 'undefined' && typeof navigator.share === 'function';
  const handleShare = async () => {
    try {
      await navigator.share({ title: activeGroup.name, text: `${t('inviteTitle')}: ${activeGroup.inviteCode}`, url: inviteUrl });
    } catch {
    }
  };

  const total = progress?.total ?? activeGroup.memberCount;
  const received = progress?.received ?? 0;

  return (
    <div className="space-y-4 sm:space-y-6 stagger">
      <section className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
        <div className="space-y-1">
          <h2 className="font-display text-xl font-semibold text-[#15221D]">
            {t('inviteTitle')}
          </h2>
          <p className="hidden sm:block text-xs text-[#56635E] font-mono break-all">
            {inviteUrl}
          </p>
        </div>

        <div className="grid grid-cols-2 sm:flex sm:flex-wrap items-stretch sm:items-center gap-2 sm:gap-3 shrink-0">
          <div className="col-span-2 sm:col-span-1 px-4 py-2.5 rounded-xl bg-[#F7F5F0] border border-[#E3DFD6] font-mono text-lg sm:text-sm font-semibold tracking-[0.2em] sm:tracking-wider text-center text-[#11342A] select-all">
            {activeGroup.inviteCode}
          </div>
          <button
            type="button"
            onClick={() => handleCopy('code', activeGroup.inviteCode)}
            className="min-h-[48px] sm:min-h-[44px] px-3 sm:px-4 py-2 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] text-sm font-medium text-[#15221D] inline-flex items-center justify-center gap-2 transition active:scale-[0.97] cursor-pointer"
          >
            {copiedField === 'code' ? (
              <Check className="w-4 h-4 text-[#11342A] animate-pop" />
            ) : (
              <Copy className="w-4 h-4" />
            )}
            <span>{copiedField === 'code' ? t('copied') : t('copyCode')}</span>
          </button>
          <button
            type="button"
            onClick={() => (canShare ? handleShare() : handleCopy('link', inviteUrl))}
            className="sm:hidden min-h-[48px] px-3 py-2 rounded-xl bg-[#11342A] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition active:scale-[0.97] cursor-pointer"
          >
            {canShare ? <Share2 className="w-4 h-4" /> : copiedField === 'link' ? <Check className="w-4 h-4 animate-pop" /> : <Link2 className="w-4 h-4" />}
            <span>{canShare ? t('shareInvite') : copiedField === 'link' ? t('copied') : t('copyLink')}</span>
          </button>
          <button
            type="button"
            onClick={() => handleCopy('link', inviteUrl)}
            className="hidden sm:inline-flex min-h-[44px] px-4 py-2 rounded-xl bg-[#11342A] hover:bg-[#1B4B3D] text-white text-sm font-semibold items-center gap-2 transition active:scale-[0.97] cursor-pointer"
          >
            {copiedField === 'link' ? (
              <Check className="w-4 h-4 animate-pop" />
            ) : (
              <Link2 className="w-4 h-4" />
            )}
            <span>{copiedField === 'link' ? t('copied') : t('copyLink')}</span>
          </button>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-6 items-start">
        <section className="lg:col-span-6 bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-xl font-semibold text-[#15221D]">
              {t('participantsTitle')} ({participants.length})
            </h2>
          </div>

          <div className="divide-y divide-[#E3DFD6] border-t border-b border-[#E3DFD6]">
            {participants.map((p) => {
              const isGroupOrganizer = p.isOrganizer;
              return (
                <div
                  key={p.id}
                  className="py-3.5 flex items-center justify-between gap-3"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <Avatar src={p.avatarUrl ?? undefined} name={p.name} size="sm" />
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-[#15221D] truncate">
                        {p.name}
                      </p>
                      <p className="text-xs text-[#56635E] truncate">
                        {isGroupOrganizer ? t('organizerBadge') : t('participantBadge')}
                        {' · '}
                        {p.hasWishlist
                          ? t('wishlistReadyLabel')
                          : t('wishlistPendingLabel')}
                      </p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {isOrganizer && (
        <section className="lg:col-span-6 bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-5">
          <div>
            <h2 className="font-display text-xl font-semibold text-[#15221D]">
              {t('exceptionsTitle')}
            </h2>
            <p className="text-xs text-[#56635E] mt-1 leading-relaxed">
              {t('exceptionsSub')}
            </p>
          </div>

          {activeGroup.exceptions.length === 0 ? (
            <p className="text-sm text-[#56635E] py-2">{t('noExceptions')}</p>
          ) : (
            <div className="divide-y divide-[#E3DFD6] border-t border-b border-[#E3DFD6]">
              {activeGroup.exceptions.map((ex) => {
                return (
                  <div
                    key={ex.id}
                    className="py-3 flex items-center justify-between gap-3 animate-rise"
                  >
                    <span className="text-sm font-medium text-[#15221D] min-w-0 break-words">
                      {memberName(ex.userAId)} ↔ {memberName(ex.userBId)}
                    </span>
                    {isOrganizer && activeGroup.status === 'open' && (
                      <button
                        type="button"
                        onClick={() => removeExceptionPair(ex.id)}
                        className="shrink-0 min-h-[40px] min-w-[40px] justify-center px-2 sm:px-3 py-1 rounded-lg text-xs font-medium text-[#A81E2B] hover:bg-[#A81E2B]/5 inline-flex items-center gap-1 cursor-pointer"
                        aria-label={t('removeException')}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        <span className="hidden min-[400px]:inline">{t('removeException')}</span>
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {isOrganizer && activeGroup.status === 'open' ? (
            <form onSubmit={handleAddException} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <select
                  value={personA}
                  onChange={(e) => setPersonA(e.target.value)}
                  className="min-h-[44px] px-3 py-2 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
                >
                  <option value="">{t('personALabel')}</option>
                  {participants.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
                <select
                  value={personB}
                  onChange={(e) => setPersonB(e.target.value)}
                  className="min-h-[44px] px-3 py-2 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
                >
                  <option value="">{t('personBLabel')}</option>
                  {participants
                    .filter((p) => p.id !== personA)
                    .map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                </select>
              </div>

              <button
                type="submit"
                disabled={busy || !personA || !personB || personA === personB}
                className="w-full sm:w-auto justify-center min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] disabled:opacity-40 text-sm font-medium text-[#15221D] inline-flex items-center gap-2 transition active:scale-[0.98] cursor-pointer"
              >
                <Plus className="w-4 h-4" />
                <span>{t('addExceptionBtn')}</span>
              </button>
            </form>
          ) : (
            activeGroup.status !== 'open' && (
              <p className="text-xs text-[#56635E]">{t('exceptionsLocked')}</p>
            )
          )}

          {isOrganizer && activeGroup.status === 'open' && (
            <div className="pt-4 border-t border-[#E3DFD6] space-y-3">
              {drawError && (
                <div
                  className="p-4 rounded-xl bg-[#A81E2B]/5 border border-[#A81E2B]/25 flex items-start gap-3 text-sm text-[#A81E2B]"
                  role="alert"
                >
                  <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
                  <span>{drawError}</span>
                </div>
              )}

              <button
                type="button"
                onClick={handleRunDraw}
                disabled={busy}
                className="disabled:opacity-50 w-full min-h-[48px] px-5 py-3 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition active:scale-[0.98] cursor-pointer"
              >
                <Sparkles className="w-4 h-4" />
                <span>{t('startDrawBtn')}</span>
              </button>
            </div>
          )}

          {isOrganizer && (activeGroup.status === 'drawn' || activeGroup.status === 'revealed') && (
            <div className="pt-4 border-t border-[#E3DFD6] space-y-3">
              <h3 className="text-sm font-semibold text-[#15221D]">{t('organizerControlsTitle')}</h3>
              <p className="text-xs text-[#56635E] leading-relaxed">
                {activeGroup.status === 'drawn' ? t('revealNowHint') : t('closeGroupHint')}
              </p>
              {activeGroup.status === 'drawn' ? (
                <button
                  type="button"
                  onClick={() => setDialog('reveal')}
                  disabled={busy}
                  className="disabled:opacity-50 w-full min-h-[48px] px-5 py-3 rounded-xl bg-[#11342A] hover:bg-[#1B4B3D] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 transition active:scale-[0.98] cursor-pointer"
                >
                  <Eye className="w-4 h-4" />
                  <span>{t('revealNowBtn')}</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setDialog('close')}
                  disabled={busy}
                  className="disabled:opacity-50 w-full min-h-[48px] px-5 py-3 rounded-xl border border-[#A81E2B] text-[#A81E2B] hover:bg-[#A81E2B]/5 text-sm font-semibold inline-flex items-center justify-center gap-2 transition active:scale-[0.98] cursor-pointer"
                >
                  <Archive className="w-4 h-4" />
                  <span>{t('closeGroupBtn')}</span>
                </button>
              )}
            </div>
          )}

          <ConfirmDialog
            open={dialog === 'reveal'}
            title={t('revealDialogTitle')}
            icon={<Eye className="w-5 h-5" />}
            confirmLabel={t('revealDialogConfirm')}
            cancelLabel={t('cancel')}
            busyLabel={t('loadingLabel')}
            onConfirm={revealNow}
            onClose={() => setDialog(null)}
          >
            <p>
              {t('revealDialogBody', {
                group: activeGroup.name,
                date: formatDateLocalized(activeGroup.deliveryDate, language),
              })}
            </p>
            <p className="text-[#15221D] font-mono tabular-nums text-xs">
              {t('revealDialogStats', {
                votes: progress?.revealVotes ?? 0,
                needed: progress?.revealVotesNeeded ?? total,
                purchased: progress?.purchased ?? 0,
                total,
              })}
            </p>
            <p>{t('revealDialogNotify')}</p>
            <p className="font-medium text-[#15221D]">{t('irreversibleNote')}</p>
          </ConfirmDialog>

          <ConfirmDialog
            open={dialog === 'close'}
            title={t('closeDialogTitle')}
            tone="danger"
            icon={<Archive className="w-5 h-5" />}
            confirmLabel={t('closeDialogConfirm')}
            cancelLabel={t('cancel')}
            busyLabel={t('loadingLabel')}
            onConfirm={closeGroup}
            onClose={() => setDialog(null)}
          >
            <p>{t('closeDialogBody', { group: activeGroup.name })}</p>
            <ul className="list-disc pl-5 space-y-1">
              <li>{t('closeDialogPointWishlists')}</li>
              <li>{t('closeDialogPointStatuses')}</li>
              <li>{t('closeDialogPointChats')}</li>
            </ul>
            {received < total && (
              <p className="p-3 rounded-xl bg-[#B07D2B]/10 text-[#7A5418] text-xs">
                {t('closeDialogNotReceived', { received, total })}
              </p>
            )}
            <p className="font-medium text-[#15221D]">{t('irreversibleNote')}</p>
          </ConfirmDialog>

          {activeGroup.status === 'closed' && (
            <p className="pt-4 border-t border-[#E3DFD6] text-xs text-[#56635E] flex items-center gap-2">
              <Archive className="w-4 h-4 shrink-0" />
              {t('groupClosedNote')}
            </p>
          )}
        </section>
        )}
      </div>
    </div>
  );
};
