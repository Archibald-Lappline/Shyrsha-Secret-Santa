export type Language = 'kk' | 'ru' | 'en';

export type AuthProvider = 'email' | 'telegram';

export type CurrencyCode = 'KZT' | 'RUB' | 'USD' | 'EUR';

export type GroupStatus = 'open' | 'drawing' | 'drawn' | 'revealed' | 'closed';

export interface User {
  id: string;
  name: string;
  firstName: string;
  lastName: string | null;
  avatarUrl: string | null;
  language: Language;
  authProvider: AuthProvider;
  contact: string;
  createdAt: string;
}

export interface AuthResponse {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
  user: User;
  isNewUser: boolean;
}

export interface Profile {
  id: string;
  name: string;
  avatarUrl: string | null;
}

export interface Member extends Profile {
  isOrganizer: boolean;
  joinedAt: string;
  hasWishlist: boolean;
}

export interface ExceptionPair {
  id: string;
  userAId: string;
  userBId: string;
}

export interface GroupSummary {
  id: string;
  name: string;
  budget: number;
  currency: CurrencyCode;
  drawDate: string;
  deliveryDate: string;
  status: GroupStatus;
  organizerId: string;
  isOrganizer: boolean;
  memberCount: number;
}

export interface Group extends GroupSummary {
  drawnAt: string | null;
  revealedAt: string | null;
  closedAt: string | null;
  inviteCode: string;
  inviteUrl: string;
  members: Member[];
  exceptions: ExceptionPair[];
}

export interface WishlistItem {
  id: string;
  name: string;
  comment: string;
  link: string;
}

export interface Wishlist {
  userId: string;
  groupId: string;
  items: WishlistItem[];
  sizes: string;
  doNotGive: string;
  updatedAt: string | null;
}

export interface GivingSide {
  pairId: string;
  recipient: Profile;
  giftPurchased: boolean;
  giftReceived: boolean;
}

export interface ReceivingSide {
  pairId: string;
  giftPurchased: boolean;
  giftReceived: boolean;
  giver: Profile | null;
}

export interface MyAssignment {
  groupId: string;
  drawn: boolean;
  revealed: boolean;
  giving: GivingSide | null;
  receiving: ReceivingSide | null;
}

export interface Progress {
  groupId: string;
  status: GroupStatus;
  total: number;
  purchased: number;
  received: number;
  revealVotes: number;
  revealVotesNeeded: number;
  hasVoted: boolean;
  revealScheduled: boolean;
  deliveryDate: string;
}

export interface RevealedPair {
  giver: Profile;
  recipient: Profile;
  giftPurchased: boolean;
  giftReceived: boolean;
}

export type ChatRole = 'giver' | 'recipient';

export interface ChatMessage {
  id: string;
  pairId: string;
  senderRole: ChatRole;
  mine: boolean;
  text: string;
  createdAt: string;
  readAt: string | null;
}

export type NotificationType = 'draw' | 'draw_failed' | 'message' | 'delivery' | 'reveal' | 'closed';

export interface AppNotification {
  id: string;
  type: NotificationType;
  groupId: string | null;
  groupName: string | null;
  daysLeft: number | null;
  titleKey: string;
  bodyKey: string;
  title: string;
  body: string;
  params: Record<string, unknown>;
  read: boolean;
  createdAt: string;
}

export type WorkspaceTab = 'overview' | 'wishlist' | 'chat' | 'group';
