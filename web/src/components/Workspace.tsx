import React, { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { Bell, Check, ChevronDown, Gift, Heart, LogIn, MessageSquare, Plus, Users } from 'lucide-react';
import { useExchange } from '../context/ExchangeContext';
import { Language, WorkspaceTab } from '../types';
import { Avatar } from './Avatar';
import { ChatTab } from './ChatTab';
import { AccountModal, CreateGroupModal, JoinGroupModal } from './GroupModals';
import { GroupSettingsTab } from './GroupSettingsTab';
import { NotificationsDrawer } from './NotificationsDrawer';
import { OverviewTab } from './OverviewTab';
import { Sheet } from './Sheet';
import { Toast } from './Toast';
import { WishlistTab } from './WishlistTab';

const LANG_OPTIONS: { code: Language; label: string }[] = [
  { code: 'kk', label: 'ҚАЗ' },
  { code: 'ru', label: 'РУС' },
  { code: 'en', label: 'ENG' },
];

export const Workspace: React.FC = () => {
  const {
    language,
    setLanguage,
    t,
    currentUser,
    myGroups,
    activeGroup,
    setActiveGroupId,
    pendingInviteCode,
    clearPendingInviteCode,
    unreadNotificationsCount,
    toastMessage,
    groupLoading,
  } = useExchange();

  const [tab, setTab] = useState<WorkspaceTab>('overview');
  const [chatMode, setChatMode] = useState<'toRecipient' | 'fromGiver'>('toRecipient');
  const [createOpen, setCreateOpen] = useState(false);
  const [joinOpen, setJoinOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    if (pendingInviteCode) {
      setJoinOpen(true);
    }
  }, [pendingInviteCode]);

  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [tab, activeGroup?.id]);

  if (!currentUser) return null;

  const navItems: { id: WorkspaceTab; label: string; short: string; icon: React.FC<{ className?: string }> }[] = [
    { id: 'overview', label: t('navOverview'), short: t('navOverview'), icon: Gift },
    { id: 'wishlist', label: t('navWishlist'), short: t('navWishlist'), icon: Heart },
    { id: 'chat', label: t('navChat'), short: t('navChat'), icon: MessageSquare },
    { id: 'group', label: t('navGroup'), short: t('navGroupShort'), icon: Users },
  ];

  const handleOpenChatMode = (mode: 'toRecipient' | 'fromGiver') => {
    setChatMode(mode);
    setTab('chat');
  };

  const openFromMenu = (open: () => void) => {
    setMenuOpen(false);
    open();
  };

  const groupButtons = (onPick: (id: string) => void, dark: boolean) =>
    myGroups.map((g) => {
      const isActive = g.id === activeGroup?.id;
      return (
        <button
          key={g.id}
          type="button"
          onClick={() => onPick(g.id)}
          aria-current={isActive ? 'true' : undefined}
          className={`relative w-full min-h-[48px] lg:min-h-[44px] px-3 py-2 rounded-xl text-left text-sm font-medium transition-colors flex items-center justify-between gap-2 cursor-pointer ${
            dark
              ? isActive
                ? 'text-white'
                : 'text-[#C8D5CF] hover:bg-[#1B4B3D]/50 hover:text-white'
              : isActive
              ? 'bg-[#11342A]/5 text-[#11342A]'
              : 'text-[#15221D] hover:bg-[#F7F5F0] active:bg-[#F7F5F0]'
          }`}
        >
          {dark && isActive && (
            <motion.span
              layoutId="sidebar-active-group"
              className="absolute inset-0 rounded-xl bg-[#1B4B3D]"
              transition={{ type: 'spring', damping: 30, stiffness: 380 }}
            />
          )}
          <span className="relative truncate">{g.name}</span>
          <span className="relative flex items-center gap-2 shrink-0">
            <span className="text-[11px] font-mono tabular-nums opacity-75">{g.memberCount}</span>
            {!dark && isActive && <Check className="w-4 h-4 text-[#A81E2B]" />}
          </span>
        </button>
      );
    });

  const langSwitch = (dark: boolean) => (
    <div className={`grid grid-cols-3 gap-1 p-1 rounded-xl ${dark ? 'bg-[#0D261F]' : 'bg-[#F7F5F0] border border-[#E3DFD6]'}`}>
      {LANG_OPTIONS.map((opt) => {
        const active = language === opt.code;
        return (
          <button
            key={opt.code}
            type="button"
            onClick={() => setLanguage(opt.code)}
            aria-pressed={active}
            className={`relative min-h-[40px] lg:min-h-[34px] rounded-lg text-xs font-medium transition-colors cursor-pointer ${
              active
                ? dark
                  ? 'text-[#11342A]'
                  : 'text-white'
                : dark
                ? 'text-[#C8D5CF] hover:text-white'
                : 'text-[#56635E]'
            }`}
          >
            {active && (
              <motion.span
                layoutId={dark ? 'lang-pill-dark' : 'lang-pill-light'}
                className={`absolute inset-0 rounded-lg ${dark ? 'bg-[#F7F5F0]' : 'bg-[#11342A]'}`}
                transition={{ type: 'spring', damping: 30, stiffness: 400 }}
              />
            )}
            <span className="relative">{opt.label}</span>
          </button>
        );
      })}
    </div>
  );

  const badge = unreadNotificationsCount > 9 ? '9+' : String(unreadNotificationsCount);

  return (
    <div className="min-h-dvh bg-[#F7F5F0] text-[#15221D] flex flex-col lg:flex-row">
      <aside className="hidden lg:flex lg:w-[260px] lg:flex-col lg:fixed lg:inset-y-0 bg-[#11342A] text-[#F7F5F0] border-r border-[#1B4B3D]">
        <div className="px-6 py-5 border-b border-[#1B4B3D]">
          <span className="font-display text-2xl font-semibold tracking-tight whitespace-nowrap flex items-center gap-2.5">
            <img src="/favicon.png" alt="" width={32} height={32} className="w-8 h-8" />
            {t('brand')}
          </span>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-5 space-y-6">
          <div className="space-y-2">
            <div className="px-2 flex items-center justify-between">
              <span className="text-xs font-medium text-[#C8D5CF]">{t('myGroupsHeader')}</span>
              <button
                type="button"
                onClick={() => setJoinOpen(true)}
                className="text-xs font-medium text-[#E3DFD6] hover:text-white underline underline-offset-4 cursor-pointer"
              >
                {t('joinExistingShort')}
              </button>
            </div>
            <div className="space-y-1">{groupButtons(setActiveGroupId, true)}</div>
          </div>

          <div className="px-2">{langSwitch(true)}</div>
        </div>

        <div className="p-4 border-t border-[#1B4B3D] space-y-2">
          <button
            type="button"
            onClick={() => setNotifOpen(true)}
            className="w-full min-h-[44px] px-3 py-2 rounded-xl hover:bg-[#1B4B3D]/60 flex items-center justify-between text-sm font-medium text-[#E3DFD6] transition-colors cursor-pointer"
          >
            <span className="flex items-center gap-2.5">
              <Bell className="w-4 h-4" />
              <span>{t('notificationsTitle')}</span>
            </span>
            {unreadNotificationsCount > 0 && (
              <motion.span
                key={unreadNotificationsCount}
                initial={{ scale: 0.6 }}
                animate={{ scale: 1 }}
                className="font-mono tabular-nums text-xs font-semibold px-2 py-0.5 rounded-md bg-[#A81E2B] text-white"
              >
                {unreadNotificationsCount}
              </motion.span>
            )}
          </button>

          <button
            type="button"
            onClick={() => setAccountOpen(true)}
            className="w-full min-h-[52px] px-3 py-2 rounded-xl hover:bg-[#1B4B3D]/60 flex items-center gap-3 text-left transition-colors cursor-pointer"
          >
            <Avatar src={currentUser.avatarUrl ?? undefined} name={currentUser.name} size="sm" />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-white truncate">{currentUser.name}</p>
              <p className="text-xs text-[#C8D5CF] truncate">{currentUser.contact}</p>
            </div>
          </button>
        </div>
      </aside>

      <div className="flex-1 min-w-0 lg:pl-[260px] flex flex-col min-h-dvh">
        <header className="hidden lg:flex items-center justify-between gap-8 px-8 py-4 bg-white border-b border-[#E3DFD6] sticky top-0 z-30">
          <div className="min-w-0">
            <span className="font-display text-lg font-semibold text-[#15221D] truncate block">
              {activeGroup ? activeGroup.name : t('brand')}
            </span>
          </div>

          <nav className="flex items-center gap-6">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                aria-current={tab === item.id ? 'page' : undefined}
                className={`relative py-1 text-sm font-medium whitespace-nowrap shrink-0 transition-colors cursor-pointer ${
                  tab === item.id ? 'text-[#11342A]' : 'text-[#56635E] hover:text-[#15221D]'
                }`}
              >
                {item.label}
                {tab === item.id && (
                  <motion.span
                    layoutId="desktop-tab-underline"
                    className="absolute left-0 right-0 -bottom-[3px] h-0.5 rounded-full bg-[#A81E2B]"
                    transition={{ type: 'spring', damping: 30, stiffness: 400 }}
                  />
                )}
              </button>
            ))}
          </nav>

          <div className="shrink-0">
            <button
              type="button"
              onClick={() => setCreateOpen(true)}
              className="min-h-[40px] px-4 py-2 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-xs font-semibold inline-flex items-center gap-2 whitespace-nowrap shrink-0 active:scale-[0.97] transition cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>{t('primaryCreateGroup')}</span>
            </button>
          </div>
        </header>

        <header className="lg:hidden sticky top-0 z-30 pt-[env(safe-area-inset-top)] bg-white/90 backdrop-blur-md border-b border-[#E3DFD6]">
          <div className="h-[56px] px-2 sm:px-4 flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setMenuOpen(true)}
              className="min-w-0 min-h-[44px] px-2 rounded-xl flex items-center gap-1.5 active:bg-[#F7F5F0] transition-colors cursor-pointer"
              aria-label={t('switchGroupLabel')}
              aria-haspopup="dialog"
            >
              <span className="font-display text-lg font-semibold text-[#11342A] truncate">
                {activeGroup ? activeGroup.name : t('brand')}
              </span>
              <ChevronDown
                className={`w-4 h-4 text-[#56635E] shrink-0 transition-transform duration-200 ${menuOpen ? 'rotate-180' : ''}`}
              />
            </button>

            <div className="flex items-center gap-1 shrink-0">
              <button
                type="button"
                onClick={() => setNotifOpen(true)}
                className="relative min-h-[44px] min-w-[44px] flex items-center justify-center rounded-xl text-[#15221D] active:bg-[#F7F5F0] cursor-pointer"
                aria-label={t('notificationsTitle')}
              >
                <Bell className="w-5 h-5" />
                <AnimatePresence>
                  {unreadNotificationsCount > 0 && (
                    <motion.span
                      key="badge"
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                      exit={{ scale: 0 }}
                      transition={{ type: 'spring', damping: 14, stiffness: 400 }}
                      className="absolute top-1.5 right-1 min-w-[18px] h-[18px] px-1 text-[10px] font-mono font-bold text-white bg-[#A81E2B] rounded-full flex items-center justify-center ring-2 ring-white"
                    >
                      {badge}
                    </motion.span>
                  )}
                </AnimatePresence>
              </button>

              <button
                type="button"
                onClick={() => setAccountOpen(true)}
                className="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-xl active:scale-95 transition cursor-pointer"
                aria-label={t('accountTitle')}
              >
                <Avatar src={currentUser.avatarUrl ?? undefined} name={currentUser.name} size="sm" />
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 max-w-6xl w-full mx-auto px-3 sm:px-6 lg:px-8 py-4 sm:py-6 pb-[calc(84px+env(safe-area-inset-bottom))] lg:pb-10">
          {groupLoading ? (
            <div className="py-16 flex flex-col items-center gap-3 text-sm text-[#56635E]" role="status">
              <span className="w-6 h-6 rounded-full border-2 border-[#E3DFD6] border-t-[#11342A] animate-spin" />
              {t('loadingLabel')}
            </div>
          ) : !activeGroup ? (
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white border border-[#E3DFD6] rounded-2xl p-6 sm:p-12 text-center max-w-xl mx-auto my-4 sm:my-8 space-y-5"
            >
              <motion.div
                initial={{ rotate: -12, scale: 0.8 }}
                animate={{ rotate: [-12, 8, -4, 0], scale: 1 }}
                transition={{ duration: 0.8, delay: 0.1 }}
                className="w-14 h-14 mx-auto rounded-2xl bg-[#A81E2B]/10 text-[#A81E2B] flex items-center justify-center"
              >
                <Gift className="w-7 h-7" />
              </motion.div>
              <h1 className="font-display text-2xl font-semibold text-[#15221D]">{t('noGroupTitle')}</h1>
              <p className="text-sm text-[#56635E] leading-relaxed">{t('noGroupBody')}</p>
              <div className="flex flex-col sm:flex-row sm:flex-wrap items-stretch sm:items-center justify-center gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setCreateOpen(true)}
                  className="min-h-[48px] sm:min-h-[44px] px-5 py-2.5 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 active:scale-[0.98] transition cursor-pointer"
                >
                  <Plus className="w-4 h-4" />
                  <span>{t('createGroupBtn')}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setJoinOpen(true)}
                  className="min-h-[48px] sm:min-h-[44px] px-5 py-2.5 rounded-xl border border-[#E3DFD6] hover:bg-[#F7F5F0] text-sm font-medium text-[#15221D] inline-flex items-center justify-center gap-2 active:scale-[0.98] transition cursor-pointer"
                >
                  <LogIn className="w-4 h-4" />
                  <span>{t('joinGroupBtn')}</span>
                </button>
              </div>
            </motion.div>
          ) : (
            <AnimatePresence mode="wait" initial={false}>
              <motion.div
                key={`${activeGroup.id}:${tab}`}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.18, ease: 'easeOut' }}
              >
                {tab === 'overview' && <OverviewTab onNavigateTab={setTab} onOpenChatMode={handleOpenChatMode} />}
                {tab === 'wishlist' && <WishlistTab />}
                {tab === 'chat' && <ChatTab mode={chatMode} onChangeMode={setChatMode} />}
                {tab === 'group' && <GroupSettingsTab />}
              </motion.div>
            </AnimatePresence>
          )}
        </main>
      </div>

      <nav
        className="lg:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/90 backdrop-blur-md border-t border-[#E3DFD6] pb-[env(safe-area-inset-bottom)]"
        aria-label={t('brand')}
      >
        <div className="h-[64px] max-w-xl mx-auto grid grid-cols-4 items-center px-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                aria-current={active ? 'page' : undefined}
                aria-label={item.label}
                className={`relative h-full flex flex-col items-center justify-center gap-1 transition-colors cursor-pointer ${
                  active ? 'text-[#A81E2B]' : 'text-[#56635E] active:text-[#15221D]'
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="mobile-tab-pill"
                    className="absolute top-2 w-14 h-8 rounded-full bg-[#A81E2B]/10"
                    transition={{ type: 'spring', damping: 28, stiffness: 400 }}
                  />
                )}
                <motion.span
                  className="relative h-8 flex items-center"
                  animate={{ scale: active ? 1.08 : 1, y: active ? -1 : 0 }}
                  transition={{ type: 'spring', damping: 18, stiffness: 420 }}
                >
                  <Icon className="w-5 h-5" />
                </motion.span>
                <span className="relative text-[11px] md:text-xs font-medium tracking-tight truncate max-w-full px-1 -mt-1">
                  {item.short}
                </span>
              </button>
            );
          })}
        </div>
      </nav>

      <Toast message={toastMessage} withNav />

      <Sheet open={menuOpen} onClose={() => setMenuOpen(false)} title={t('groupsMenuTitle')} closeLabel={t('cancel')}>
        <div className="space-y-5">
          {myGroups.length > 0 && (
            <div className="space-y-1 -mx-1">
              {groupButtons((id) => {
                setActiveGroupId(id);
                setMenuOpen(false);
              }, false)}
            </div>
          )}

          <div className="grid grid-cols-1 min-[400px]:grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => openFromMenu(() => setCreateOpen(true))}
              className="min-h-[48px] px-4 py-2 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 active:scale-[0.98] transition cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              {t('primaryCreateGroup')}
            </button>
            <button
              type="button"
              onClick={() => openFromMenu(() => setJoinOpen(true))}
              className="min-h-[48px] px-4 py-2 rounded-xl border border-[#E3DFD6] text-sm font-medium text-[#15221D] inline-flex items-center justify-center gap-2 active:scale-[0.98] transition cursor-pointer"
            >
              <LogIn className="w-4 h-4" />
              {t('joinExistingShort')}
            </button>
          </div>

          <div className="pt-4 border-t border-[#E3DFD6] space-y-2">
            <p className="text-xs font-medium text-[#56635E]">{t('languageLabel')}</p>
            {langSwitch(false)}
          </div>
        </div>
      </Sheet>

      <CreateGroupModal open={createOpen} onClose={() => setCreateOpen(false)} />
      <JoinGroupModal
        open={joinOpen}
        initialCode={pendingInviteCode ?? ''}
        onClose={() => {
          setJoinOpen(false);
          clearPendingInviteCode();
        }}
      />
      <AccountModal open={accountOpen} onClose={() => setAccountOpen(false)} />
      <NotificationsDrawer open={notifOpen} onClose={() => setNotifOpen(false)} />
    </div>
  );
};
