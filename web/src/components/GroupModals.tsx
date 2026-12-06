import React, { useEffect, useState } from 'react';
import { AvatarChoice, useExchange } from '../context/ExchangeContext';
import { CurrencyCode } from '../types';
import { getTodayISO } from '../utils/helpers';
import { Avatar } from './Avatar';
import { Sheet } from './Sheet';

interface CreateGroupModalProps {
  open: boolean;
  onClose: () => void;
}

export const CreateGroupModal: React.FC<CreateGroupModalProps> = ({ open, onClose }) => {
  const { t, createGroup } = useExchange();
  const today = getTodayISO();
  const [name, setName] = useState('');
  const [budget, setBudget] = useState('25000');
  const [currency, setCurrency] = useState<CurrencyCode>('KZT');
  const [drawDate, setDrawDate] = useState('2026-12-20');
  const [deliveryDate, setDeliveryDate] = useState('2026-12-30');
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || busy) return;
    setBusy(true);
    const res = await createGroup({
      name: name.trim(),
      budget: Math.max(0, Number(budget) || 0),
      currency,
      drawDate: drawDate || today,
      deliveryDate: deliveryDate || today,
    });
    setBusy(false);
    if (!res.ok) {
      setErrorMsg(res.message ?? null);
      return;
    }
    setErrorMsg(null);
    setName('');
    onClose();
  };

  return (
    <Sheet open={open} onClose={onClose} title={t('createModalTitle')} closeLabel={t('cancel')} width="sm:max-w-lg" locked={busy}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#15221D] mb-1.5">
              {t('groupNameLabel')}
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t('groupNamePlaceholder')}
              className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-[#15221D] mb-1.5">
                {t('budgetLabel')}
              </label>
              <input
                type="number"
                inputMode="numeric"
                min={0}
                required
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm font-mono tabular-nums focus:outline-none focus:ring-2 focus:ring-[#11342A]"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[#15221D] mb-1.5">
                {t('currencyLabel')}
              </label>
              <select
                value={currency}
                onChange={(e) => setCurrency(e.target.value as CurrencyCode)}
                className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
              >
                <option value="KZT">KZT (₸)</option>
                <option value="RUB">RUB (₽)</option>
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 min-[400px]:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-[#15221D] mb-1.5">
                {t('drawDateLabel')}
              </label>
              <input
                type="date"
                required
                value={drawDate}
                onChange={(e) => setDrawDate(e.target.value)}
                className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm font-mono tabular-nums focus:outline-none focus:ring-2 focus:ring-[#11342A]"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[#15221D] mb-1.5">
                {t('deliveryDateLabel')}
              </label>
              <input
                type="date"
                required
                min={drawDate}
                value={deliveryDate}
                onChange={(e) => setDeliveryDate(e.target.value)}
                className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm font-mono tabular-nums focus:outline-none focus:ring-2 focus:ring-[#11342A]"
              />
            </div>
          </div>

          {errorMsg && (
            <p className="text-xs font-medium text-[#A81E2B]" role="alert">
              {errorMsg}
            </p>
          )}

          <div className="pt-3 grid grid-cols-1 sm:flex sm:justify-end gap-2 sm:gap-3">
            <button
              type="submit"
              disabled={busy}
              className="sm:order-2 disabled:opacity-50 min-h-[48px] sm:min-h-[44px] px-5 py-2 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-sm font-semibold active:scale-[0.98] transition cursor-pointer"
            >
              {busy ? t('loadingLabel') : t('createSaveBtn')}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="sm:order-1 min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl border border-[#E3DFD6] text-sm font-medium text-[#15221D] hover:bg-[#F7F5F0] active:scale-[0.98] transition cursor-pointer"
            >
              {t('cancel')}
            </button>
          </div>
        </form>
    </Sheet>
  );
};

interface JoinGroupModalProps {
  open: boolean;
  onClose: () => void;
  initialCode?: string;
}

export const JoinGroupModal: React.FC<JoinGroupModalProps> = ({
  open,
  onClose,
  initialCode = '',
}) => {
  const { t, joinGroupByCode, showToast } = useExchange();
  const [code, setCode] = useState(initialCode);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (open && initialCode) {
      setCode(initialCode);
    }
  }, [open, initialCode]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    const res = await joinGroupByCode(code.trim());
    setBusy(false);
    if (!res.ok) {
      if (res.code === 'already_member') {
        setCode('');
        showToast(res.message ?? t('joinSuccess'));
        onClose();
        return;
      }
      setErrorMsg(res.message ?? t('joinInvalid'));
      return;
    }
    setErrorMsg(null);
    setCode('');
    showToast(t('joinSuccess'));
    onClose();
  };

  return (
    <Sheet open={open} onClose={onClose} title={t('joinModalTitle')} closeLabel={t('cancel')} locked={busy}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#15221D] mb-1.5">
              {t('joinCodeLabel')}
            </label>
            <input
              type="text"
              required
              value={code}
              onChange={(e) => {
                setCode(e.target.value);
                setErrorMsg(null);
              }}
              placeholder={t('joinCodePlaceholder')}
              autoCapitalize="characters"
              autoCorrect="off"
              spellCheck={false}
              className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm font-mono uppercase tracking-wider focus:outline-none focus:ring-2 focus:ring-[#11342A]"
            />
          </div>

          {errorMsg && (
            <p className="text-xs font-medium text-[#A81E2B]" role="alert">
              {errorMsg}
            </p>
          )}

          <div className="pt-2 grid grid-cols-1 sm:flex sm:justify-end gap-2 sm:gap-3">
            <button
              type="submit"
              disabled={busy}
              className="sm:order-2 disabled:opacity-50 min-h-[48px] sm:min-h-[44px] px-5 py-2 rounded-xl bg-[#11342A] hover:bg-[#1B4B3D] text-white text-sm font-semibold active:scale-[0.98] transition cursor-pointer"
            >
              {busy ? t('loadingLabel') : t('joinGroupBtn')}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="sm:order-1 min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl border border-[#E3DFD6] text-sm font-medium text-[#15221D] hover:bg-[#F7F5F0] active:scale-[0.98] transition cursor-pointer"
            >
              {t('cancel')}
            </button>
          </div>
        </form>
    </Sheet>
  );
};

interface AccountModalProps {
  open: boolean;
  onClose: () => void;
}

const modalInput =
  'w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]';

export const AccountModal: React.FC<AccountModalProps> = ({ open, onClose }) => {
  const { t, currentUser, signOut, updateProfile, deleteAccount, showToast } = useExchange();
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [avatar, setAvatar] = useState<AvatarChoice | null | undefined>(undefined);
  const [preview, setPreview] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [deleting, setDeleting] = useState(false);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteError, setDeleteError] = useState<string | null>(null);

  useEffect(() => {
    if (open && currentUser) {
      setFirstName(currentUser.firstName);
      setLastName(currentUser.lastName ?? '');
      setAvatar(undefined);
      setPreview(null);
      setDeleting(false);
      setDeletePassword('');
      setDeleteError(null);
    }
  }, [open, currentUser]);

  useEffect(() => {
    if (!(avatar instanceof File)) return;
    const url = URL.createObjectURL(avatar);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [avatar]);

  if (!currentUser) return <Sheet open={false} onClose={onClose} closeLabel={t('cancel')}>{null}</Sheet>;

  const hasPassword = currentUser.authProvider === 'email';
  const shownAvatar =
    avatar === null
      ? undefined
      : avatar instanceof File
      ? preview ?? undefined
      : currentUser.avatarUrl ?? undefined;
  const firstChanged = firstName.trim() !== '' && firstName.trim() !== currentUser.firstName;
  const lastChanged = lastName.trim() !== (currentUser.lastName ?? '');
  const avatarChanged = avatar !== undefined && !(avatar === null && !currentUser.avatarUrl);
  const dirty = firstChanged || lastChanged || avatarChanged;
  const shownName = [firstName.trim() || currentUser.firstName, lastName.trim()].filter(Boolean).join(' ');

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dirty || busy) return;
    setBusy(true);
    const ok = await updateProfile({
      firstName: firstChanged ? firstName.trim() : undefined,
      lastName: lastChanged ? lastName.trim() : undefined,
      avatar: avatarChanged ? avatar : undefined,
    });
    setBusy(false);
    if (ok) {
      showToast(t('profileSaved'));
      setAvatar(undefined);
    }
  };

  const handleDelete = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setDeleteError(null);
    const res = await deleteAccount(hasPassword ? deletePassword : undefined);
    setBusy(false);
    if (res.ok) onClose();
    else setDeleteError(res.message ?? t('deleteAccountTitle'));
  };

  return (
    <Sheet open={open} onClose={onClose} title={t('accountTitle')} closeLabel={t('cancel')} locked={busy}>
        <form onSubmit={handleSave} className="space-y-4">
          <div className="flex items-center gap-4">
            <Avatar src={shownAvatar} name={shownName} size="lg" />
            <div className="min-w-0">
              <p className="text-base font-semibold text-[#15221D] truncate">{shownName}</p>
              <p className="text-xs text-[#56635E] truncate mt-0.5">
                {currentUser.authProvider === 'email' ? t('loginMethodEmail') : t('loginMethodTelegram')}
                {' · '}
                {currentUser.contact}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="profile-first-name" className="block text-sm font-medium text-[#15221D] mb-1.5">
                {t('firstNameLabel')}
              </label>
              <input
                id="profile-first-name"
                type="text"
                required
                autoComplete="given-name"
                value={firstName}
                maxLength={80}
                onChange={(e) => setFirstName(e.target.value)}
                className={modalInput}
              />
            </div>
            <div>
              <label htmlFor="profile-last-name" className="block text-sm font-medium text-[#15221D] mb-1.5">
                {t('lastNameLabel')}
              </label>
              <input
                id="profile-last-name"
                type="text"
                autoComplete="family-name"
                value={lastName}
                maxLength={80}
                placeholder={t('lastNamePlaceholder')}
                onChange={(e) => setLastName(e.target.value)}
                className={modalInput}
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-[#15221D] mb-2">{t('changeAvatar')}</label>
            <div className="flex flex-wrap items-center gap-2.5">
              <label className="min-h-[44px] px-3 inline-flex items-center rounded-xl border border-dashed border-[#E3DFD6] text-xs font-medium text-[#56635E] hover:bg-[#F7F5F0] cursor-pointer">
                {currentUser.avatarUrl || avatar ? t('replacePhoto') : t('customAvatarUpload')}
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) setAvatar(file);
                    e.target.value = '';
                  }}
                />
              </label>
              {(currentUser.avatarUrl || avatar) && avatar !== null && (
                <button
                  type="button"
                  onClick={() => setAvatar(null)}
                  className="min-h-[44px] px-3 inline-flex items-center rounded-xl text-xs font-medium text-[#56635E] hover:text-[#A81E2B] hover:bg-[#F7F5F0] cursor-pointer"
                >
                  {t('removeAvatar')}
                </button>
              )}
            </div>
          </div>

          <div className="pt-4 border-t border-[#E3DFD6] flex flex-col-reverse sm:flex-row sm:items-center sm:justify-between gap-2 sm:gap-3">
            <button
              type="button"
              onClick={async () => {
                await signOut();
                onClose();
              }}
              className="min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl border border-[#E3DFD6] text-sm font-medium text-[#A81E2B] hover:bg-[#A81E2B]/5 active:scale-[0.98] transition cursor-pointer"
            >
              {t('signOut')}
            </button>
            <div className="grid grid-cols-2 sm:flex sm:items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="min-h-[48px] sm:min-h-[44px] px-4 py-2 rounded-xl border border-[#E3DFD6] sm:border-transparent text-sm font-medium text-[#56635E] hover:text-[#15221D] active:scale-[0.98] transition cursor-pointer"
              >
                {t('cancel')}
              </button>
              <button
                type="submit"
                disabled={!dirty || busy}
                className="disabled:opacity-50 min-h-[48px] sm:min-h-[44px] px-5 py-2 rounded-xl bg-[#11342A] hover:bg-[#1B4B3D] text-white text-sm font-semibold active:scale-[0.98] transition cursor-pointer"
              >
                {t('saveBtn')}
              </button>
            </div>
          </div>
        </form>

        <div className="mt-6 pt-4 border-t border-[#E3DFD6]">
          {!deleting ? (
            <button
              type="button"
              onClick={() => setDeleting(true)}
              className="min-h-[44px] text-xs font-medium text-[#A81E2B] hover:underline underline-offset-4 cursor-pointer"
            >
              {t('deleteAccountBtn')}
            </button>
          ) : (
            <form onSubmit={handleDelete} className="animate-rise space-y-3 p-4 rounded-xl border border-[#A81E2B]/25 bg-[#A81E2B]/5">
              <h3 className="text-sm font-semibold text-[#A81E2B]">{t('deleteAccountTitle')}</h3>
              <p className="text-xs text-[#56635E] leading-relaxed">{t('deleteAccountHint')}</p>
              {hasPassword && (
                <div>
                  <label htmlFor="delete-password" className="block text-xs font-medium text-[#15221D] mb-1.5">
                    {t('deleteAccountPassword')}
                  </label>
                  <input
                    id="delete-password"
                    type="password"
                    required
                    autoComplete="current-password"
                    value={deletePassword}
                    onChange={(e) => setDeletePassword(e.target.value)}
                    className={modalInput}
                  />
                </div>
              )}
              {deleteError && (
                <p className="text-xs text-[#A81E2B] font-medium" role="alert">
                  {deleteError}
                </p>
              )}
              <div className="grid grid-cols-2 sm:flex sm:items-center sm:justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setDeleting(false)}
                  className="min-h-[44px] sm:min-h-[40px] px-3 py-2 rounded-xl text-xs font-medium text-[#56635E] hover:text-[#15221D] cursor-pointer"
                >
                  {t('cancel')}
                </button>
                <button
                  type="submit"
                  disabled={busy || (hasPassword && !deletePassword)}
                  className="disabled:opacity-50 min-h-[44px] sm:min-h-[40px] px-4 py-2 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-xs font-semibold active:scale-[0.98] transition cursor-pointer"
                >
                  {t('deleteAccountConfirmBtn')}
                </button>
              </div>
            </form>
          )}
        </div>
    </Sheet>
  );
};
