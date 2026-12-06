import type {
  AppNotification,
  AuthResponse,
  ChatMessage,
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

export const API_BASE: string = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? '';

const TOKENS_KEY = 'shyrsha_tokens_v1';

interface Tokens {
  accessToken: string;
  refreshToken: string;
}

export interface VerificationSent {
  email: string;
  expiresIn: number;
  resendIn: number;
  debugCode: string | null;
}

export interface TelegramStart {
  token: string;
  code: string;
  botUrl: string;
  expiresIn: number;
}

export interface TelegramStatus {
  status: 'pending' | 'confirmed' | 'cancelled' | 'expired';
  auth: AuthResponse | null;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly params: Record<string, unknown> = {}
  ) {
    super(message);
  }
}

let tokens: Tokens | null = readTokens();
let currentLanguage: Language = 'en';
const authLostListeners = new Set<() => void>();

function readTokens(): Tokens | null {
  try {
    const raw = localStorage.getItem(TOKENS_KEY);
    return raw ? (JSON.parse(raw) as Tokens) : null;
  } catch {
    return null;
  }
}

function saveTokens(next: Tokens | null) {
  tokens = next;
  try {
    if (next) localStorage.setItem(TOKENS_KEY, JSON.stringify(next));
    else localStorage.removeItem(TOKENS_KEY);
  } catch {
  }
}

export function hasSession(): boolean {
  return tokens !== null;
}

export function getAccessToken(): string | null {
  return tokens?.accessToken ?? null;
}

export function setApiLanguage(lang: Language) {
  currentLanguage = lang;
}

export function onAuthLost(listener: () => void): () => void {
  authLostListeners.add(listener);
  return () => authLostListeners.delete(listener);
}

function acceptSession(response: AuthResponse): AuthResponse {
  saveTokens({ accessToken: response.accessToken, refreshToken: response.refreshToken });
  return response;
}

let refreshing: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  if (!tokens) return false;
  if (!refreshing) {
    const refreshToken = tokens.refreshToken;
    refreshing = (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refreshToken }),
        });
        if (!res.ok) return false;
        acceptSession((await res.json()) as AuthResponse);
        return true;
      } catch {
        return false;
      } finally {
        refreshing = null;
      }
    })();
  }
  return refreshing;
}

type Body = Record<string, unknown> | FormData | undefined;

async function request<T>(method: string, path: string, body?: Body, retried = false): Promise<T> {
  const headers: Record<string, string> = { 'Accept-Language': currentLanguage };
  if (tokens) headers.Authorization = `Bearer ${tokens.accessToken}`;
  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { method, headers, body: payload });
  } catch {
    throw new ApiError(0, 'network_error', networkErrorMessage());
  }

  if (res.status === 401 && tokens && !retried && !path.startsWith('/api/v1/auth/')) {
    if (await refreshSession()) return request<T>(method, path, body, true);
    saveTokens(null);
    authLostListeners.forEach((l) => l());
  }

  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error;
    throw new ApiError(
      res.status,
      err?.code ?? 'http_error',
      err?.message ?? `HTTP ${res.status}`,
      err?.params ?? {}
    );
  }
  return data as T;
}

function networkErrorMessage(): string {
  return currentLanguage === 'ru'
    ? 'Нет связи с сервером. Проверьте подключение.'
    : currentLanguage === 'kk'
    ? 'Сервермен байланыс жоқ. Қосылымды тексеріңіз.'
    : 'Cannot reach the server. Check your connection.';
}

const get = <T>(path: string) => request<T>('GET', path);
const post = <T>(path: string, body?: Body) => request<T>('POST', path, body ?? {});
const put = <T>(path: string, body?: Body) => request<T>('PUT', path, body);
const patch = <T>(path: string, body?: Body) => request<T>('PATCH', path, body);
const del = <T>(path: string) => request<T>('DELETE', path);

export function websocketUrl(path: string): string {
  const base = API_BASE || window.location.origin;
  return base.replace(/^http/, 'ws') + path;
}

export const api = {
  register: (payload: {
    email: string;
    password: string;
    name: string;
    lastName?: string;
    avatarUrl?: string;
    language: Language;
  }) =>
    post<VerificationSent>('/api/v1/register', payload),
  verifyEmail: async (email: string, code: string) =>
    acceptSession(await post<AuthResponse>('/api/v1/register/verify', { email, code })),
  resendCode: (email: string) => post<VerificationSent>('/api/v1/register/resend', { email }),
  login: async (email: string, password: string) =>
    acceptSession(await post<AuthResponse>('/api/v1/auth/login', { email, password })),
  telegramConfig: () => get<{ enabled: boolean; botUsername: string | null }>('/api/v1/auth/telegram/config'),
  telegramStart: (language: Language) =>
    post<TelegramStart>('/api/v1/auth/telegram/start', { language }),
  telegramStatus: async (token: string) => {
    const result = await get<TelegramStatus>(`/api/v1/auth/telegram/status/${encodeURIComponent(token)}`);
    if (result.status === 'confirmed' && result.auth) acceptSession(result.auth);
    return result;
  },
  logout: async () => {
    const refreshToken = tokens?.refreshToken;
    saveTokens(null);
    if (refreshToken) {
      await request('POST', '/api/v1/auth/logout', { refreshToken }).catch(() => undefined);
    }
  },

  me: () => get<User>('/api/v1/users/me'),
  updateMe: (payload: Partial<Pick<User, 'firstName' | 'lastName' | 'avatarUrl' | 'language'>>) =>
    patch<User>('/api/v1/users/me', payload),
  deleteAccount: async (password?: string) => {
    await post<void>('/api/v1/users/me/delete', password ? { password } : {});
    saveTokens(null);
  },
  uploadAvatar: (file: Blob) => {
    const form = new FormData();
    form.append('file', file);
    return request<User>('POST', '/api/v1/users/me/avatar', form);
  },

  myGroups: () => get<GroupSummary[]>('/api/v1/groups'),
  group: (id: string) => get<Group>(`/api/v1/groups/${id}`),
  createGroup: (payload: {
    name: string;
    budget: number;
    currency: CurrencyCode;
    drawDate: string;
    deliveryDate: string;
  }) => post<Group>('/api/v1/groups', payload),
  joinGroup: (code: string) => post<Group>('/api/v1/invites/join', { code }),
  addException: (groupId: string, userAId: string, userBId: string) =>
    post<{ id: string }>(`/api/v1/groups/${groupId}/exceptions`, { userAId, userBId }),
  removeException: (groupId: string, exceptionId: string) =>
    del<void>(`/api/v1/groups/${groupId}/exceptions/${exceptionId}`),

  myWishlist: (groupId: string) => get<Wishlist>(`/api/v1/groups/${groupId}/wishlist`),
  memberWishlist: (groupId: string, userId: string) =>
    get<Wishlist>(`/api/v1/groups/${groupId}/members/${userId}/wishlist`),
  saveWishlistPrefs: (groupId: string, sizes: string, doNotGive: string) =>
    put<Wishlist>(`/api/v1/groups/${groupId}/wishlist`, { sizes, doNotGive }),
  addWishlistItem: (groupId: string, item: Omit<WishlistItem, 'id'>) =>
    post<WishlistItem>(`/api/v1/groups/${groupId}/wishlist/items`, item),
  removeWishlistItem: (groupId: string, itemId: string) =>
    del<void>(`/api/v1/groups/${groupId}/wishlist/items/${itemId}`),

  runDraw: (groupId: string) => post<{ status: string }>(`/api/v1/groups/${groupId}/draw`),
  myAssignment: (groupId: string) => get<MyAssignment>(`/api/v1/groups/${groupId}/assignment`),
  setPurchased: (groupId: string, value: boolean) =>
    put<MyAssignment>(`/api/v1/groups/${groupId}/assignment/purchased`, { value }),
  setReceived: (groupId: string, value: boolean) =>
    put<MyAssignment>(`/api/v1/groups/${groupId}/assignment/received`, { value }),
  progress: (groupId: string) => get<Progress>(`/api/v1/groups/${groupId}/progress`),
  voteReveal: (groupId: string) => post<Progress>(`/api/v1/groups/${groupId}/reveal/votes`),
  revealNow: (groupId: string) => post<Progress>(`/api/v1/groups/${groupId}/reveal`),
  closeGroup: (groupId: string) => post<Progress>(`/api/v1/groups/${groupId}/close`),
  revealedPairs: (groupId: string) =>
    get<{ groupId: string; revealedAt: string; pairs: RevealedPair[] }>(`/api/v1/groups/${groupId}/reveal`),

  messages: (pairId: string) =>
    get<{ items: ChatMessage[]; hasMore: boolean }>(`/api/v1/pairs/${pairId}/messages?limit=100`),
  sendMessage: (pairId: string, text: string) => post<ChatMessage>(`/api/v1/pairs/${pairId}/messages`, { text }),
  markChatRead: (pairId: string) => post<{ updated: number }>(`/api/v1/pairs/${pairId}/read`),

  notifications: (lang: Language) =>
    get<{ items: AppNotification[]; unreadCount: number }>(`/api/v1/notifications?limit=50&lang=${lang}`),
  markNotificationRead: (id: string) => post<void>(`/api/v1/notifications/${id}/read`),
  markAllNotificationsRead: () => post<void>('/api/v1/notifications/read-all'),
  pushConfig: () => get<{ enabled: boolean; vapidPublicKey: string | null }>('/api/v1/push/config'),
  subscribePush: (subscription: PushSubscriptionJSON) =>
    post<unknown>('/api/v1/push/subscriptions', subscription as unknown as Record<string, unknown>),
};
