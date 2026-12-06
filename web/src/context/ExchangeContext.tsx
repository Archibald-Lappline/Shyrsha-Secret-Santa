import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { api, ApiError, hasSession, onAuthLost, setApiLanguage, VerificationSent } from '../api/client';
import { enablePush, pushSupported, syncPushSubscription } from '../api/push';
import { translations, TranslationKey } from '../i18n/translations';
import {
  AuthResponse,
  AppNotification,
  CurrencyCode,
  Group,
  GroupSummary,
  Language,
  MyAssignment,
  Progress,
  RevealedPair,
  User,
  Wishlist,
  WishlistItem,
} from '../types';

const LANGUAGE_KEY = 'shyrsha_language';
const ACTIVE_GROUP_KEY = 'shyrsha_active_group';
const POLL_MS = 30_000;

export type AvatarChoice = File;

interface ActionResult {
  ok: boolean;
  message?: string;
  code?: string;
}

interface ExchangeContextValue {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: TranslationKey, params?: Record<string, string | number>) => string;

  booting: boolean;
  currentUser: User | null;
  register: (payload: {
    email: string;
    password: string;
    name: string;
    lastName?: string;
    avatar?: AvatarChoice;
  }) => Promise<VerificationSent>;
  verifyEmail: (email: string, code: string, avatar?: AvatarChoice) => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  completeTelegramLogin: (auth: AuthResponse) => Promise<void>;
  updateProfile: (payload: { firstName?: string; lastName?: string; avatar?: AvatarChoice | null }) => Promise<boolean>;
  deleteAccount: (password?: string) => Promise<ActionResult>;
  signOut: () => Promise<void>;

  myGroups: GroupSummary[];
  activeGroupId: string | null;
  setActiveGroupId: (id: string | null) => void;
  activeGroup: Group | null;
  groupLoading: boolean;
  assignment: MyAssignment | null;
  progress: Progress | null;
  revealedPairs: RevealedPair[] | null;
  myWishlist: Wishlist | null;
  recipientWishlist: Wishlist | null;
  refreshActiveGroup: () => Promise<void>;

  pendingInviteCode: string | null;
  clearPendingInviteCode: () => void;

  createGroup: (payload: {
    name: string;
    budget: number;
    currency: CurrencyCode;
    drawDate: string;
    deliveryDate: string;
  }) => Promise<ActionResult>;
  joinGroupByCode: (codeOrUrl: string) => Promise<ActionResult>;
  addExceptionPair: (userAId: string, userBId: string) => Promise<ActionResult>;
  removeExceptionPair: (exceptionId: string) => Promise<ActionResult>;
  runDraw: () => Promise<ActionResult>;
  revealNow: () => Promise<ActionResult>;
  closeGroup: () => Promise<ActionResult>;
  addWishlistItem: (item: Omit<WishlistItem, 'id'>) => Promise<ActionResult>;
  removeWishlistItem: (itemId: string) => Promise<ActionResult>;
  updateWishlistPrefs: (sizes: string, doNotGive: string) => Promise<ActionResult>;
  setGiftPurchased: (value: boolean) => Promise<ActionResult>;
  setGiftReceived: (value: boolean) => Promise<ActionResult>;
  voteToReveal: () => Promise<ActionResult>;

  notifications: AppNotification[];
  unreadNotificationsCount: number;
  markAllNotificationsRead: () => void;
  markNotificationRead: (id: string) => void;
  pushPermission: NotificationPermission | 'unsupported';
  requestPushPermission: () => Promise<void>;

  toastMessage: string | null;
  showToast: (msg: string) => void;
}

const ExchangeContext = createContext<ExchangeContextValue | null>(null);

function initialLanguage(): Language {
  try {
    const saved = localStorage.getItem(LANGUAGE_KEY);
    if (saved === 'en' || saved === 'ru' || saved === 'kk') return saved;
  } catch {
  }
  const browser = typeof navigator !== 'undefined' ? navigator.language.slice(0, 2) : 'en';
  return browser === 'ru' || browser === 'kk' ? browser : 'en';
}

function readQueryParam(name: string): string | null {
  try {
    return new URLSearchParams(window.location.search).get(name);
  } catch {
    return null;
  }
}

function removeQueryParam(name: string) {
  try {
    const url = new URL(window.location.href);
    if (!url.searchParams.has(name)) return;
    url.searchParams.delete(name);
    window.history.replaceState({}, '', url.toString());
  } catch {
  }
}

function failure(err: unknown): ActionResult {
  if (err instanceof ApiError) return { ok: false, message: err.message, code: err.code };
  return { ok: false, message: String(err) };
}

export const ExchangeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguageState] = useState<Language>(initialLanguage);
  const [booting, setBooting] = useState(hasSession());
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [myGroups, setMyGroups] = useState<GroupSummary[]>([]);
  const [activeGroupId, setActiveGroupIdState] = useState<string | null>(
    () => readQueryParam('group') ?? localStorage.getItem(ACTIVE_GROUP_KEY)
  );
  const [activeGroup, setActiveGroup] = useState<Group | null>(null);
  const [groupLoading, setGroupLoading] = useState(false);
  const [assignment, setAssignment] = useState<MyAssignment | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [revealedPairs, setRevealedPairs] = useState<RevealedPair[] | null>(null);
  const [myWishlist, setMyWishlist] = useState<Wishlist | null>(null);
  const [recipientWishlist, setRecipientWishlist] = useState<Wishlist | null>(null);
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [unreadNotificationsCount, setUnreadCount] = useState(0);
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [pendingInviteCode, setPendingInviteCode] = useState<string | null>(() => {
    const code = readQueryParam('invite');
    return code ? code.trim().toUpperCase() : null;
  });
  const [pushPermission, setPushPermission] = useState<NotificationPermission | 'unsupported'>(() =>
    pushSupported() ? Notification.permission : 'unsupported'
  );

  const serverPushRef = useRef(false);
  const seenNotificationIds = useRef<Set<string> | null>(null);
  const loadSeq = useRef(0);

  setApiLanguage(language);

  const t = useCallback(
    (key: TranslationKey, params?: Record<string, string | number>): string => {
      const dict = translations[language] ?? translations.en;
      let text: string = dict[key] ?? translations.en[key] ?? key;
      if (params) {
        for (const [k, v] of Object.entries(params)) {
          text = text.replace(`{${k}}`, String(v));
        }
      }
      return text;
    },
    [language]
  );

  const showToast = useCallback((msg: string) => setToastMessage(msg), []);

  useEffect(() => {
    if (!toastMessage) return;
    const timer = window.setTimeout(() => setToastMessage(null), 4000);
    return () => window.clearTimeout(timer);
  }, [toastMessage]);

  const setActiveGroupId = useCallback((id: string | null) => {
    setActiveGroupIdState(id);
    try {
      if (id) localStorage.setItem(ACTIVE_GROUP_KEY, id);
      else localStorage.removeItem(ACTIVE_GROUP_KEY);
    } catch {
    }
    removeQueryParam('group');
  }, []);

  const resetSessionState = useCallback(() => {
    setCurrentUser(null);
    setMyGroups([]);
    setActiveGroup(null);
    setAssignment(null);
    setProgress(null);
    setRevealedPairs(null);
    setMyWishlist(null);
    setRecipientWishlist(null);
    setNotifications([]);
    setUnreadCount(0);
    seenNotificationIds.current = null;
    serverPushRef.current = false;
  }, []);

  useEffect(() => onAuthLost(resetSessionState), [resetSessionState]);

  const loadGroups = useCallback(async () => {
    const groups = await api.myGroups();
    setMyGroups(groups);
    return groups;
  }, []);

  const loadNotifications = useCallback(async () => {
    const page = await api.notifications(language);
    setNotifications(page.items);
    setUnreadCount(page.unreadCount);

    const seen = seenNotificationIds.current;
    if (seen && !serverPushRef.current && pushSupported() && Notification.permission === 'granted') {
      for (const n of page.items) {
        if (!n.read && !seen.has(n.id)) {
          try {
            new Notification(n.title, { body: n.body, tag: n.id });
          } catch {
          }
        }
      }
    }
    seenNotificationIds.current = new Set(page.items.map((n) => n.id));
  }, [language]);

  const loadActiveGroup = useCallback(async (groupId: string) => {
    const seq = ++loadSeq.current;
    const stale = () => seq !== loadSeq.current;
    const group = await api.group(groupId);
    const [mine, myAssignment, groupProgress] = await Promise.all([
      api.myWishlist(groupId),
      api.myAssignment(groupId),
      api.progress(groupId),
    ]);
    const [recipientList, reveal] = await Promise.all([
      myAssignment.giving
        ? api.memberWishlist(groupId, myAssignment.giving.recipient.id).catch(() => null)
        : Promise.resolve(null),
      myAssignment.revealed ? api.revealedPairs(groupId).catch(() => null) : Promise.resolve(null),
    ]);
    if (stale()) return;
    setActiveGroup(group);
    setMyWishlist(mine);
    setAssignment(myAssignment);
    setProgress(groupProgress);
    setRecipientWishlist(recipientList);
    setRevealedPairs(reveal?.pairs ?? null);
    setMyGroups((prev) =>
      prev.map((g) => (g.id === group.id ? { ...g, status: group.status, memberCount: group.memberCount } : g))
    );
  }, []);

  const refreshActiveGroup = useCallback(async () => {
    if (!activeGroupId) return;
    try {
      await loadActiveGroup(activeGroupId);
    } catch (err) {
      if (err instanceof ApiError && (err.code === 'group_not_found' || err.code === 'not_group_member')) {
        setActiveGroupId(null);
        await loadGroups().catch(() => undefined);
      }
    }
  }, [activeGroupId, loadActiveGroup, loadGroups, setActiveGroupId]);

  useEffect(() => {
    if (!hasSession()) return;
    let cancelled = false;
    (async () => {
      try {
        const user = await api.me();
        if (cancelled) return;
        setCurrentUser(user);
      } catch {
        if (!cancelled) resetSessionState();
      } finally {
        if (!cancelled) setBooting(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [resetSessionState]);

  const userId = currentUser?.id ?? null;
  useEffect(() => {
    if (!userId) return;
    loadGroups()
      .then((groups) => {
        setActiveGroupIdState((current) => {
          const valid = current && groups.some((g) => g.id === current) ? current : groups[0]?.id ?? null;
          return valid;
        });
      })
      .catch(() => undefined);
    loadNotifications().catch(() => undefined);
    syncPushSubscription().then((active) => {
      serverPushRef.current = active;
    });
  }, [userId, loadGroups, loadNotifications]);

  useEffect(() => {
    if (!userId || !activeGroupId) {
      setActiveGroup(null);
      setAssignment(null);
      setProgress(null);
      setRevealedPairs(null);
      setMyWishlist(null);
      setRecipientWishlist(null);
      return;
    }
    if (activeGroup?.id !== activeGroupId) {
      setActiveGroup(null);
      setGroupLoading(true);
    }
    refreshActiveGroup().finally(() => setGroupLoading(false));
  }, [userId, activeGroupId]);

  useEffect(() => {
    if (!userId) return;
    const tick = () => {
      if (document.visibilityState !== 'visible') return;
      loadNotifications().catch(() => undefined);
      refreshActiveGroup();
    };
    const timer = window.setInterval(tick, POLL_MS);
    document.addEventListener('visibilitychange', tick);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', tick);
    };
  }, [userId, loadNotifications, refreshActiveGroup]);

  const setLanguage = useCallback(
    (lang: Language) => {
      setLanguageState(lang);
      setApiLanguage(lang);
      try {
        localStorage.setItem(LANGUAGE_KEY, lang);
      } catch {
      }
      if (currentUser && currentUser.language !== lang) {
        api.updateMe({ language: lang }).then(setCurrentUser).catch(() => undefined);
      }
    },
    [currentUser]
  );

  useEffect(() => {
    if (userId) loadNotifications().catch(() => undefined);
  }, [language]);

  const applyAvatar = useCallback(
    async (avatar: AvatarChoice | undefined): Promise<User | null> => (avatar ? api.uploadAvatar(avatar) : null),
    []
  );

  const finishLogin = useCallback(
    async (user: User, isNew: boolean, avatar?: AvatarChoice) => {
      let finalUser = user;
      if (isNew && avatar) {
        finalUser = (await applyAvatar(avatar).catch(() => null)) ?? user;
      }
      if (finalUser.language !== language) {
        finalUser = await api.updateMe({ language }).catch(() => finalUser);
      }
      setCurrentUser(finalUser);
    },
    [applyAvatar, language]
  );

  const register = useCallback(
    (payload: { email: string; password: string; name: string; lastName?: string; avatar?: AvatarChoice }) =>
      api.register({
        email: payload.email.trim(),
        password: payload.password,
        name: payload.name.trim(),
        lastName: payload.lastName?.trim() || undefined,
        language,
      }),
    [language]
  );

  const verifyEmail = useCallback(
    async (email: string, code: string, avatar?: AvatarChoice) => {
      const res = await api.verifyEmail(email.trim(), code);
      await finishLogin(res.user, res.isNewUser, avatar);
    },
    [finishLogin]
  );

  const login = useCallback(
    async (email: string, password: string) => {
      const res = await api.login(email.trim(), password);
      await finishLogin(res.user, res.isNewUser);
    },
    [finishLogin]
  );

  const completeTelegramLogin = useCallback(
    async (auth: AuthResponse) => {
      await finishLogin(auth.user, auth.isNewUser);
    },
    [finishLogin]
  );

  const updateProfile = useCallback(
    async (payload: { firstName?: string; lastName?: string; avatar?: AvatarChoice | null }) => {
      try {
        let user: User | null = null;
        const changes: Parameters<typeof api.updateMe>[0] = {};
        if (payload.firstName !== undefined) changes.firstName = payload.firstName;
        if (payload.lastName !== undefined) changes.lastName = payload.lastName;
        if (payload.avatar === null) changes.avatarUrl = null;
        if (Object.keys(changes).length) user = await api.updateMe(changes);
        if (payload.avatar) user = (await applyAvatar(payload.avatar)) ?? user;
        if (user) setCurrentUser(user);
        if (activeGroupId) refreshActiveGroup();
        return true;
      } catch (err) {
        if (err instanceof ApiError) showToast(err.message);
        return false;
      }
    },
    [applyAvatar, activeGroupId, refreshActiveGroup, showToast]
  );

  const signOut = useCallback(async () => {
    await api.logout();
    resetSessionState();
  }, [resetSessionState]);

  const deleteAccount = useCallback(
    async (password?: string): Promise<ActionResult> => {
      try {
        await api.deleteAccount(password);
        resetSessionState();
        showToast(t('accountDeletedToast'));
        return { ok: true };
      } catch (err) {
        return err instanceof ApiError ? { ok: false, message: err.message, code: err.code } : { ok: false };
      }
    },
    [resetSessionState, showToast, t]
  );

  const clearPendingInviteCode = useCallback(() => {
    setPendingInviteCode(null);
    removeQueryParam('invite');
  }, []);

  const groupAction = useCallback(
    async (fn: (groupId: string) => Promise<unknown>, opts: { toastErrors?: boolean } = {}): Promise<ActionResult> => {
      if (!activeGroupId) return { ok: false };
      try {
        await fn(activeGroupId);
        await refreshActiveGroup();
        return { ok: true };
      } catch (err) {
        const result = failure(err);
        if (opts.toastErrors !== false && result.message) showToast(result.message);
        if (err instanceof ApiError && err.status === 409) await refreshActiveGroup();
        return result;
      }
    },
    [activeGroupId, refreshActiveGroup, showToast]
  );

  const createGroup = useCallback<ExchangeContextValue['createGroup']>(
    async (payload) => {
      try {
        const group = await api.createGroup(payload);
        await loadGroups();
        setActiveGroupId(group.id);
        return { ok: true };
      } catch (err) {
        return failure(err);
      }
    },
    [loadGroups, setActiveGroupId]
  );

  const joinGroupByCode = useCallback<ExchangeContextValue['joinGroupByCode']>(
    async (codeOrUrl) => {
      try {
        const group = await api.joinGroup(codeOrUrl);
        await loadGroups();
        setActiveGroupId(group.id);
        clearPendingInviteCode();
        return { ok: true };
      } catch (err) {
        if (err instanceof ApiError && err.code === 'already_member' && typeof err.params.groupId === 'string') {
          setActiveGroupId(err.params.groupId);
          clearPendingInviteCode();
        }
        return failure(err);
      }
    },
    [loadGroups, setActiveGroupId, clearPendingInviteCode]
  );

  const runDraw = useCallback(async () => {
    const result = await groupAction((id) => api.runDraw(id), { toastErrors: false });
    if (result.ok) {
      showToast(t('drawSuccessToast'));
      loadNotifications().catch(() => undefined);
    }
    return result;
  }, [groupAction, showToast, t, loadNotifications]);

  const revealNow = useCallback(async () => {
    const result = await groupAction((id) => api.revealNow(id), { toastErrors: false });
    if (result.ok) {
      showToast(t('revealDoneToast'));
      loadNotifications().catch(() => undefined);
    }
    return result;
  }, [groupAction, showToast, t, loadNotifications]);

  const closeGroup = useCallback(async () => {
    const result = await groupAction((id) => api.closeGroup(id), { toastErrors: false });
    if (result.ok) showToast(t('groupClosedToast'));
    return result;
  }, [groupAction, showToast, t]);

  const value: ExchangeContextValue = {
    language,
    setLanguage,
    t,
    booting,
    currentUser,
    register,
    verifyEmail,
    login,
    completeTelegramLogin,
    updateProfile,
    deleteAccount,
    signOut,
    myGroups,
    activeGroupId,
    setActiveGroupId,
    activeGroup,
    groupLoading,
    assignment,
    progress,
    revealedPairs,
    myWishlist,
    recipientWishlist,
    refreshActiveGroup,
    pendingInviteCode,
    clearPendingInviteCode,
    createGroup,
    joinGroupByCode,
    addExceptionPair: (a, b) => groupAction((id) => api.addException(id, a, b)),
    removeExceptionPair: (exceptionId) => groupAction((id) => api.removeException(id, exceptionId)),
    runDraw,
    revealNow,
    closeGroup,
    addWishlistItem: (item) => groupAction((id) => api.addWishlistItem(id, item)),
    removeWishlistItem: (itemId) => groupAction((id) => api.removeWishlistItem(id, itemId)),
    updateWishlistPrefs: async (sizes, doNotGive) => {
      const result = await groupAction((id) => api.saveWishlistPrefs(id, sizes, doNotGive));
      if (result.ok) showToast(t('prefsSaved'));
      return result;
    },
    setGiftPurchased: (value) => groupAction((id) => api.setPurchased(id, value)),
    setGiftReceived: (value) => groupAction((id) => api.setReceived(id, value)),
    voteToReveal: () => groupAction((id) => api.voteReveal(id)),
    notifications,
    unreadNotificationsCount,
    markAllNotificationsRead: () => {
      setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
      setUnreadCount(0);
      api.markAllNotificationsRead().catch(() => undefined);
    },
    markNotificationRead: (id) => {
      const target = notifications.find((n) => n.id === id);
      if (!target || target.read) return;
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
      setUnreadCount((c) => Math.max(0, c - 1));
      api.markNotificationRead(id).catch(() => undefined);
    },
    pushPermission,
    requestPushPermission: async () => {
      const { permission, serverPush } = await enablePush();
      setPushPermission(pushSupported() ? permission : 'unsupported');
      serverPushRef.current = serverPush;
      if (permission === 'granted') showToast(t('pushEnabledLabel'));
    },
    toastMessage,
    showToast,
  };

  return <ExchangeContext.Provider value={value}>{children}</ExchangeContext.Provider>;
};

export function useExchange() {
  const ctx = useContext(ExchangeContext);
  if (!ctx) {
    throw new Error('useExchange must be used within ExchangeProvider');
  }
  return ctx;
}
