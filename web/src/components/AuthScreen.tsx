import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { ExternalLink, Send, Upload } from 'lucide-react';
import { api, ApiError, TelegramStart, VerificationSent } from '../api/client';
import heroImage from '../assets/hero.jpg';
import { useExchange } from '../context/ExchangeContext';
import { Language } from '../types';
import { Avatar } from './Avatar';

const LANG_OPTIONS: { code: Language; label: string }[] = [
  { code: 'kk', label: 'ҚАЗ' },
  { code: 'ru', label: 'РУС' },
  { code: 'en', label: 'ENG' },
];

const POLL_MS = 2000;

const SNOWFLAKES = Array.from({ length: 22 }, (_, i) => ({
  left: (i * 37 + 11) % 100,
  size: 2 + ((i * 7) % 4),
  duration: 7 + ((i * 13) % 8),
  delay: -((i * 29) % 15),
  drift: ((i % 5) - 2) * 14,
  opacity: 0.35 + ((i * 3) % 5) / 10,
}));

const errorText = (err: unknown) => (err instanceof ApiError ? err.message : String(err));

const isStrongPassword = (value: string) => value.length >= 8 && /\p{L}/u.test(value) && /\d/.test(value);

const inputClass =
  'w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/50 text-sm text-[#15221D] focus:outline-none focus:ring-2 focus:ring-[#11342A]';
const primaryBtn =
  'w-full min-h-[48px] px-5 py-3 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] disabled:opacity-50 text-white text-sm font-semibold transition active:scale-[0.98] cursor-pointer';

type Mode = 'login' | 'register';
type TelegramPhase = 'idle' | 'starting' | 'waiting' | 'expired' | 'cancelled';

export const AuthScreen: React.FC = () => {
  const { language, setLanguage, t, login, register, verifyEmail, completeTelegramLogin, pendingInviteCode } =
    useExchange();

  const [mode, setMode] = useState<Mode>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [lastName, setLastName] = useState('');
  const [uploadedAvatar, setUploadedAvatar] = useState<File | null>(null);
  const [uploadPreview, setUploadPreview] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [heroError, setHeroError] = useState(false);

  const [pending, setPending] = useState<VerificationSent | null>(null);
  const [code, setCode] = useState('');
  const [resendAt, setResendAt] = useState(0);
  const [now, setNow] = useState(() => Date.now());

  const [telegramEnabled, setTelegramEnabled] = useState<boolean | null>(null);
  const [tgPhase, setTgPhase] = useState<TelegramPhase>('idle');
  const [tgLogin, setTgLogin] = useState<TelegramStart | null>(null);
  const [tgError, setTgError] = useState<string | null>(null);
  const pollRef = useRef<number | null>(null);

  useEffect(() => {
    api
      .telegramConfig()
      .then((c) => setTelegramEnabled(c.enabled))
      .catch(() => setTelegramEnabled(false));
  }, []);

  useEffect(
    () => () => {
      if (uploadPreview) URL.revokeObjectURL(uploadPreview);
    },
    [uploadPreview]
  );

  const stopPolling = useCallback(() => {
    if (pollRef.current !== null) window.clearTimeout(pollRef.current);
    pollRef.current = null;
  }, []);

  useEffect(() => stopPolling, [stopPolling]);

  const switchMode = (next: Mode) => {
    setMode(next);
    setPending(null);
    setFormError(null);
  };

  const avatarChoice = uploadedAvatar ?? undefined;

  const handleUploadAvatar = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadedAvatar(file);
    setUploadPreview(URL.createObjectURL(file));
    e.target.value = '';
  };

  useEffect(() => {
    if (!pending) return;
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [pending]);

  const showCodeStep = (sent: VerificationSent) => {
    setPending(sent);
    setCode('');
    setResendAt(Date.now() + sent.resendIn * 1000);
    setNow(Date.now());
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (mode === 'register' && !isStrongPassword(password)) {
      setFormError(t('passwordTooWeak'));
      return;
    }
    setBusy(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        return;
      }
      showCodeStep(await register({ email, password, name, lastName, avatar: avatarChoice }));
    } catch (err) {
      if (err instanceof ApiError && err.code === 'email_not_verified') {
        try {
          showCodeStep(await api.resendCode(email.trim()));
        } catch (resendErr) {
          const seconds = resendErr instanceof ApiError ? Number(resendErr.params.seconds) || 0 : 0;
          showCodeStep({ email: email.trim().toLowerCase(), expiresIn: 0, resendIn: seconds, debugCode: null });
        }
      }
      setFormError(errorText(err));
    }
    setBusy(false);
  };

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pending) return;
    setBusy(true);
    setFormError(null);
    try {
      await verifyEmail(pending.email, code, mode === 'register' ? avatarChoice : undefined);
    } catch (err) {
      setFormError(errorText(err));
      setBusy(false);
    }
  };

  const handleResend = async () => {
    if (!pending) return;
    setFormError(null);
    try {
      showCodeStep(await api.resendCode(pending.email));
    } catch (err) {
      setFormError(errorText(err));
    }
  };

  const leaveCodeStep = () => {
    setPending(null);
    setCode('');
    setFormError(null);
  };

  const resendSeconds = Math.max(0, Math.ceil((resendAt - now) / 1000));

  const codePanel = pending ? (
    <form onSubmit={handleVerify} className="space-y-4">
      <h2 className="font-display text-xl font-semibold text-[#11342A]">{t('verifyTitle')}</h2>
      <p className="text-sm text-[#56635E]">{t('codeSentTo', { email: pending.email })}</p>
      {pending.debugCode && <p className="text-xs font-mono text-[#B07D2B]">{t('devCodeHint', { code: pending.debugCode })}</p>}
      <div>
        <label htmlFor="auth-code" className="block text-sm font-medium text-[#15221D] mb-1.5">
          {t('codeLabel')}
        </label>
        <input
          id="auth-code"
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          required
          autoFocus
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
          className="w-full min-h-[48px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/50 text-lg tracking-[0.5em] text-center font-mono text-[#15221D] focus:outline-none focus:ring-2 focus:ring-[#11342A]"
        />
      </div>
      {formError && (
        <p key={formError} className="text-xs text-[#A81E2B] font-medium animate-[shake_0.35s_ease-in-out]" role="alert">
          {formError}
        </p>
      )}
      <button type="submit" disabled={busy || code.length !== 6} className={primaryBtn}>
        {busy ? t('loadingLabel') : t('verifyCodeBtn')}
      </button>
      <div className="flex items-center justify-between gap-4 text-xs">
        <button
          type="button"
          onClick={leaveCodeStep}
          className="text-[#56635E] hover:text-[#15221D] underline underline-offset-4 cursor-pointer"
        >
          {t('changeEmail')}
        </button>
        {resendSeconds > 0 ? (
          <span className="text-[#56635E] tabular-nums">{t('resendIn', { seconds: resendSeconds })}</span>
        ) : (
          <button
            type="button"
            onClick={handleResend}
            className="text-[#11342A] hover:text-[#A81E2B] underline underline-offset-4 cursor-pointer"
          >
            {t('resendCode')}
          </button>
        )}
      </div>
    </form>
  ) : null;

  const poll = useCallback(
    (token: string) => {
      pollRef.current = window.setTimeout(async () => {
        try {
          const res = await api.telegramStatus(token);
          if (res.status === 'confirmed' && res.auth) {
            stopPolling();
            await completeTelegramLogin(res.auth);
            return;
          }
          if (res.status === 'expired' || res.status === 'cancelled') {
            stopPolling();
            setTgPhase(res.status);
            return;
          }
        } catch {
        }
        poll(token);
      }, POLL_MS);
    },
    [completeTelegramLogin, stopPolling]
  );

  const startTelegram = async () => {
    stopPolling();
    setTgError(null);
    setTgPhase('starting');
    const popup = window.open('', '_blank');
    try {
      const res = await api.telegramStart(language);
      setTgLogin(res);
      setTgPhase('waiting');
      if (popup) popup.location.href = res.botUrl;
      poll(res.token);
    } catch (err) {
      popup?.close();
      setTgPhase('idle');
      setTgError(errorText(err));
    }
  };

  const cancelTelegram = () => {
    stopPolling();
    setTgPhase('idle');
    setTgLogin(null);
  };

  const telegramPanel =
    tgPhase === 'waiting' || tgPhase === 'expired' || tgPhase === 'cancelled' ? (
      <div className="space-y-4 text-center">
        {tgPhase === 'waiting' && tgLogin ? (
          <>
            <p className="text-sm text-[#56635E] leading-relaxed">{t('telegramStep')}</p>
            <p className="animate-pop font-mono text-4xl font-semibold tracking-[0.3em] text-[#11342A] tabular-nums">{tgLogin.code}</p>
            <a
              href={tgLogin.botUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center gap-2 w-full min-h-[48px] px-5 py-3 rounded-xl bg-[#229ED9] hover:bg-[#1C8BC0] text-white text-sm font-semibold transition-colors"
            >
              <Send className="w-4 h-4" />
              {t('telegramOpenBot')}
              <ExternalLink className="w-3.5 h-3.5 opacity-80" />
            </a>
            <p className="text-xs text-[#56635E] flex items-center justify-center gap-2" role="status">
              <span className="inline-block w-2 h-2 rounded-full bg-[#229ED9] animate-pulse" />
              {t('telegramWaiting')}
            </p>
          </>
        ) : (
          <>
            <p className="text-sm text-[#A81E2B] font-medium" role="alert">
              {tgPhase === 'expired' ? t('telegramExpiredMsg') : t('telegramCancelledMsg')}
            </p>
            <button type="button" onClick={startTelegram} className={primaryBtn}>
              {t('telegramRetry')}
            </button>
          </>
        )}
        <button
          type="button"
          onClick={cancelTelegram}
          className="text-xs text-[#56635E] hover:text-[#15221D] underline underline-offset-4 cursor-pointer"
        >
          {t('backBtn')}
        </button>
      </div>
    ) : null;

  const telegramButton = (
    <div className="space-y-2">
      <div className="flex items-center gap-3 text-xs text-[#56635E]">
        <span className="flex-1 h-px bg-[#E3DFD6]" />
        {t('orDivider')}
        <span className="flex-1 h-px bg-[#E3DFD6]" />
      </div>
      <button
        type="button"
        onClick={startTelegram}
        disabled={telegramEnabled !== true || tgPhase === 'starting'}
        className="w-full min-h-[48px] px-5 py-3 rounded-xl border border-[#229ED9] text-[#1C8BC0] hover:bg-[#229ED9]/10 disabled:opacity-50 disabled:cursor-not-allowed text-sm font-semibold flex items-center justify-center gap-2 transition-colors cursor-pointer"
      >
        <Send className="w-4 h-4" />
        {tgPhase === 'starting' ? t('loadingLabel') : t('telegramSignInBtn')}
      </button>
      <p className="text-xs text-center text-[#56635E] leading-relaxed">
        {telegramEnabled === false ? t('telegramNotConfigured') : t('telegramLoginHint')}
      </p>
      {tgError && (
        <p className="text-xs text-center text-[#A81E2B] font-medium" role="alert">
          {tgError}
        </p>
      )}
    </div>
  );

  return (
    <div className="min-h-dvh bg-[#F7F5F0] text-[#15221D] flex flex-col">
      <header className="flex items-center justify-between gap-4 px-4 sm:px-6 lg:px-10 py-3 sm:py-4 pt-[max(0.75rem,env(safe-area-inset-top))] border-b border-[#E3DFD6] bg-white">
        <span className="font-display text-xl font-semibold tracking-tight text-[#11342A] whitespace-nowrap shrink-0 flex items-center gap-2">
          <img src="/favicon.png" alt="" width={28} height={28} className="w-7 h-7 animate-pop" />
          {t('brand')}
        </span>

        <div className="hidden md:flex items-center gap-6 text-sm text-[#56635E]">
          <span className="whitespace-nowrap shrink-0">{t('loginTitle')}</span>
        </div>

        <div className="flex items-center gap-1 p-1 bg-[#F7F5F0] border border-[#E3DFD6] rounded-lg shrink-0">
          {LANG_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              onClick={() => setLanguage(opt.code)}
              aria-pressed={language === opt.code}
              className={`relative px-3 py-1.5 min-h-[36px] text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                language === opt.code ? 'text-[#F7F5F0]' : 'text-[#56635E] hover:text-[#15221D]'
              }`}
            >
              {language === opt.code && (
                <motion.span
                  layoutId="auth-lang-pill"
                  className="absolute inset-0 rounded-md bg-[#11342A]"
                  transition={{ type: 'spring', damping: 30, stiffness: 400 }}
                />
              )}
              <span className="relative">{opt.label}</span>
            </button>
          ))}
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-3 sm:px-6 lg:px-10 py-3 sm:py-8 lg:py-12 pb-[max(1rem,env(safe-area-inset-bottom))] grid grid-cols-1 md:grid-cols-12 gap-3 sm:gap-6 lg:gap-8 items-stretch">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}
          className="md:col-span-5 lg:col-span-6 relative rounded-2xl overflow-hidden border border-[#E3DFD6] bg-[#11342A] min-h-[168px] sm:min-h-[240px] md:min-h-[480px] lg:min-h-[540px] flex flex-col justify-end"
        >
          {!heroError ? (
            <img
              src={heroImage}
              alt={t('loginTitle')}
              referrerPolicy="no-referrer"
              onError={() => setHeroError(true)}
              className="absolute inset-0 w-full h-full object-cover scale-105 animate-[hero-zoom_18s_ease-out_both]"
            />
          ) : (
            <div className="absolute inset-0 bg-gradient-to-br from-[#11342A] via-[#1B4B3D] to-[#283B32]" />
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-[#0D261F]/90 via-[#0D261F]/45 to-transparent" />

          <div className="absolute inset-0 overflow-hidden pointer-events-none" aria-hidden="true">
            {SNOWFLAKES.map((f, i) => (
              <span
                key={i}
                className="snowflake"
                style={
                  {
                    left: `${f.left}%`,
                    width: f.size,
                    height: f.size,
                    opacity: f.opacity,
                    animationDuration: `${f.duration}s`,
                    animationDelay: `${f.delay}s`,
                    '--drift': `${f.drift}px`,
                  } as React.CSSProperties
                }
              />
            ))}
          </div>

          <div className="relative z-10 p-5 sm:p-8 text-[#F7F5F0] space-y-2 sm:space-y-3">
            <h1 className="font-display text-2xl sm:text-4xl font-semibold leading-tight text-balance">
              {t('loginTitle')}
            </h1>
            <p className="hidden min-[400px]:block text-sm sm:text-base text-[#E3DFD6] leading-relaxed max-w-md">
              {t('loginSubtitle')}
            </p>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.08, ease: [0.2, 0.8, 0.2, 1] }}
          className="md:col-span-7 lg:col-span-6 bg-white border border-[#E3DFD6] rounded-2xl p-5 sm:p-8 flex flex-col justify-center"
        >
          <div>
            {pendingInviteCode && (
              <div className="mb-6 p-4 rounded-xl bg-[#F7F5F0] border border-[#E3DFD6] flex items-center justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold text-[#11342A]">{t('inviteBannerTitle')}</p>
                  <p className="text-xs text-[#56635E] mt-0.5 font-mono tabular-nums">
                    {t('inviteCodeCaption')}: {pendingInviteCode}
                  </p>
                </div>
              </div>
            )}

            <div className="grid grid-cols-2 gap-1 p-1 bg-[#F7F5F0] border border-[#E3DFD6] rounded-xl mb-6" role="tablist">
              {(['login', 'register'] as Mode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  role="tab"
                  aria-selected={mode === m}
                  onClick={() => switchMode(m)}
                  className={`relative min-h-[44px] px-3 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap cursor-pointer ${
                    mode === m ? 'text-[#11342A]' : 'text-[#56635E] hover:text-[#15221D]'
                  }`}
                >
                  {mode === m && (
                    <motion.span
                      layoutId="auth-mode-pill"
                      className="absolute inset-0 rounded-lg bg-white shadow-sm border border-[#E3DFD6]"
                      transition={{ type: 'spring', damping: 30, stiffness: 400 }}
                    />
                  )}
                  <span className="relative">{m === 'login' ? t('signInTab') : t('registerTab')}</span>
                </button>
              ))}
            </div>

            <AnimatePresence mode="wait" initial={false}>
            <motion.div
              key={telegramPanel ? 'telegram' : codePanel ? 'code' : mode}
              initial={{ opacity: 0, x: 16 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -16 }}
              transition={{ duration: 0.18, ease: 'easeOut' }}
            >
            {telegramPanel ?? codePanel ?? (
              <form onSubmit={handleSubmit} className="space-y-4">
                {mode === 'register' && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label htmlFor="auth-name" className="block text-sm font-medium text-[#15221D] mb-1.5">
                        {t('firstNameLabel')}
                      </label>
                      <input
                        id="auth-name"
                        type="text"
                        required
                        autoComplete="given-name"
                        maxLength={80}
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        placeholder={t('namePlaceholder')}
                        className={inputClass}
                      />
                    </div>
                    <div>
                      <label htmlFor="auth-last-name" className="block text-sm font-medium text-[#15221D] mb-1.5">
                        {t('lastNameLabel')}
                      </label>
                      <input
                        id="auth-last-name"
                        type="text"
                        autoComplete="family-name"
                        maxLength={80}
                        value={lastName}
                        onChange={(e) => setLastName(e.target.value)}
                        placeholder={t('lastNamePlaceholder')}
                        className={inputClass}
                      />
                    </div>
                  </div>
                )}

                <div>
                  <label htmlFor="auth-email" className="block text-sm font-medium text-[#15221D] mb-1.5">
                    {t('emailLabel')}
                  </label>
                  <input
                    id="auth-email"
                    type="email"
                    inputMode="email"
                    autoCapitalize="off"
                    autoCorrect="off"
                    spellCheck={false}
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder={t('emailPlaceholder')}
                    className={inputClass}
                  />
                </div>

                <div>
                  <label htmlFor="auth-password" className="block text-sm font-medium text-[#15221D] mb-1.5">
                    {t('passwordLabel')}
                  </label>
                  <input
                    id="auth-password"
                    type="password"
                    required
                    minLength={mode === 'register' ? 8 : undefined}
                    maxLength={128}
                    autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={mode === 'register' ? t('passwordPlaceholder') : undefined}
                    className={inputClass}
                  />
                  {mode === 'register' && <p className="text-xs text-[#56635E] mt-1.5">{t('passwordHint')}</p>}
                </div>

                {mode === 'register' && (
                  <div>
                    <label className="block text-sm font-medium text-[#15221D] mb-1">{t('avatarLabel')}</label>
                    <p className="text-xs text-[#56635E] mb-2">{t('newAccountHint')}</p>
                    <div className="flex flex-wrap items-center gap-3">
                      <Avatar src={uploadPreview ?? undefined} name={[name, lastName].join(' ').trim() || '?'} size="lg" />
                      <label className="min-h-[44px] px-3.5 py-2 rounded-xl border border-[#E3DFD6] text-xs font-medium text-[#15221D] hover:bg-[#F7F5F0] flex items-center gap-2 cursor-pointer transition-colors">
                        <Upload className="w-4 h-4" />
                        <span>{uploadedAvatar ? t('replacePhoto') : t('customAvatarUpload')}</span>
                        <input
                          type="file"
                          accept="image/png,image/jpeg,image/webp,image/gif"
                          onChange={handleUploadAvatar}
                          className="sr-only"
                        />
                      </label>
                      {uploadedAvatar && (
                        <button
                          type="button"
                          onClick={() => {
                            setUploadedAvatar(null);
                            setUploadPreview(null);
                          }}
                          className="min-h-[44px] px-3 rounded-xl text-xs font-medium text-[#56635E] hover:text-[#A81E2B] hover:bg-[#F7F5F0] cursor-pointer"
                        >
                          {t('removeAvatar')}
                        </button>
                      )}
                    </div>
                  </div>
                )}

                {formError && (
                  <p key={formError} className="text-xs text-[#A81E2B] font-medium animate-[shake_0.35s_ease-in-out]" role="alert">
                    {formError}
                  </p>
                )}

                <button type="submit" disabled={busy} className={primaryBtn}>
                  {busy ? t('loadingLabel') : mode === 'login' ? t('signInBtn') : t('registerBtn')}
                </button>

                <p className="text-xs text-center text-[#56635E]">
                  {mode === 'login' ? t('noAccountYet') : t('haveAccount')}{' '}
                  <button
                    type="button"
                    onClick={() => switchMode(mode === 'login' ? 'register' : 'login')}
                    className="text-[#11342A] hover:text-[#A81E2B] font-medium underline underline-offset-4 cursor-pointer"
                  >
                    {mode === 'login' ? t('registerTab') : t('signInTab')}
                  </button>
                </p>

                {telegramButton}
              </form>
            )}
            </motion.div>
            </AnimatePresence>
          </div>
        </motion.div>
      </main>
    </div>
  );
};
