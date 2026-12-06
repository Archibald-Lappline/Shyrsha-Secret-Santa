import hashlib
import hmac
import math
import secrets
import uuid
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.email_verifications_repository import EmailVerificationsRepository
from app.application.refresh_tokens_repository import RefreshTokensRepository
from app.application.users_repository import UsersRepository
from app.domain.entities.auth import (
    LoginEntity,
    RegisterEntity,
    TokenEntity,
    VerificationSentEntity,
    VerifyEmailEntity,
)
from app.domain.models import EmailVerification, RefreshToken, User
from app.domain.models.base import ensure_aware, utcnow
from app.infrastructure.errors import AppError
from app.infrastructure.mailer import EmailSendError, send_verification_code
from app.infrastructure.media_storage import validate_avatar_url
from app.infrastructure.security import create_access_token, new_secret_token, sha256_hex
from app.infrastructure.users_service import UsersService
from app.settings import get_auth_data, settings


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.users_repository = UsersRepository(db)
        self.refresh_tokens_repository = RefreshTokensRepository(db)
        self.verifications_repository = EmailVerificationsRepository(db)

    async def register(self, data: RegisterEntity, language: str) -> VerificationSentEntity:
        email = data.email.strip().lower()
        if not self.is_strong_password(data.password):
            raise AppError("password_weak", 422)

        user = await self.users_repository.get_by_email(email)
        if user is not None and user.email_verified:
            raise AppError("email_taken", 409)

        avatar_url = validate_avatar_url(data.avatar_url)
        lang = data.language or language
        if user is None:
            user = User(
                first_name=data.name,
                last_name=data.last_name or None,
                email=email,
                avatar_url=avatar_url,
                language=lang,
            )
            user.set_password(data.password)
            try:
                await self.users_repository.add(user)
            except IntegrityError as exc:
                await self.db.rollback()
                raise AppError("email_taken", 409) from exc
        else:
            user.first_name = data.name
            user.last_name = data.last_name or None
            user.avatar_url = avatar_url
            user.language = lang
            user.set_password(data.password)
        return await self._send_code(user, strict=False)

    async def resend_code(self, email: str) -> VerificationSentEntity:
        user = await self.users_repository.get_by_email(email.strip().lower())
        if user is None or user.email_verified:
            return VerificationSentEntity(
                email=email.strip().lower(),
                expires_in=settings.EMAIL_CODE_TTL_MINUTES * 60,
                resend_in=settings.EMAIL_CODE_RESEND_SECONDS,
            )
        return await self._send_code(user, strict=True)

    async def verify_email(self, data: VerifyEmailEntity) -> TokenEntity:
        user = await self.users_repository.get_by_email(data.email.strip().lower())
        verification = (
            await self.verifications_repository.get_for_user(user.id)
            if user is not None and not user.email_verified
            else None
        )
        if user is None or verification is None:
            raise AppError("email_code_expired", 400)
        if verification.attempts >= settings.EMAIL_CODE_MAX_ATTEMPTS:
            raise AppError("email_code_attempts", 429)
        if ensure_aware(verification.expires_at) < utcnow():
            raise AppError("email_code_expired", 400)

        if not hmac.compare_digest(verification.code_hash, self._code_hash(user.id, data.code)):
            verification.attempts += 1
            await self.db.commit()
            left = settings.EMAIL_CODE_MAX_ATTEMPTS - verification.attempts
            if left <= 0:
                raise AppError("email_code_attempts", 429)
            raise AppError("email_code_invalid", 400, {"attemptsLeft": left})

        user.email_verified_at = utcnow()
        user.failed_login_attempts = 0
        user.locked_until = None
        await self.verifications_repository.delete_for_user(user.id)
        tokens = self.issue_tokens(user, is_new=True)
        await self.db.commit()
        return tokens

    async def _send_code(self, user: User, *, strict: bool) -> VerificationSentEntity:
        assert user.email is not None
        now = utcnow()
        verification = await self.verifications_repository.get_for_user(user.id)
        if verification is not None:
            wait = settings.EMAIL_CODE_RESEND_SECONDS - (now - ensure_aware(verification.sent_at)).total_seconds()
            if wait > 0:
                if strict:
                    raise AppError("email_code_cooldown", 429, {"seconds": math.ceil(wait)})
                await self.db.commit()
                return VerificationSentEntity(
                    email=user.email,
                    expires_in=max(0, int((ensure_aware(verification.expires_at) - now).total_seconds())),
                    resend_in=math.ceil(wait),
                )

        code = f"{secrets.randbelow(1_000_000):06d}"
        if verification is None:
            verification = EmailVerification(user_id=user.id, code_hash="", expires_at=now, sent_at=now)
            self.verifications_repository.add(verification)
        verification.code_hash = self._code_hash(user.id, code)
        verification.attempts = 0
        verification.expires_at = now + timedelta(minutes=settings.EMAIL_CODE_TTL_MINUTES)
        verification.sent_at = now
        await self.db.commit()

        try:
            await send_verification_code(user.email, code, user.language)
        except EmailSendError as exc:
            verification.sent_at = now - timedelta(seconds=settings.EMAIL_CODE_RESEND_SECONDS)
            await self.db.commit()
            raise AppError("email_send_failed", 503) from exc

        return VerificationSentEntity(
            email=user.email,
            expires_in=settings.EMAIL_CODE_TTL_MINUTES * 60,
            resend_in=settings.EMAIL_CODE_RESEND_SECONDS,
            debug_code=code if settings.EMAIL_BACKEND == "console" and settings.EMAIL_DEBUG_CODES else None,
        )

    @staticmethod
    def _code_hash(user_id: uuid.UUID, code: str) -> str:
        message = f"{user_id}:{code}".encode()
        return hmac.new(get_auth_data()["secret_key"].encode(), message, hashlib.sha256).hexdigest()

    @staticmethod
    def is_strong_password(password: str) -> bool:
        return (
            8 <= len(password) <= 128
            and any(ch.isalpha() for ch in password)
            and any(ch.isdigit() for ch in password)
        )

    async def login(self, data: LoginEntity) -> TokenEntity:
        email = data.email.strip().lower()
        user = await self.users_repository.get_by_email(email)
        now = utcnow()
        if user is None:
            User.burn_password_check(data.password)
            raise AppError("invalid_credentials", 401)

        locked_until = ensure_aware(user.locked_until)
        if locked_until and locked_until > now:
            raise AppError("login_locked", 429, {"seconds": int((locked_until - now).total_seconds()) + 1})

        if not user.check_password(data.password):
            if user.password_hash is None:
                raise AppError("password_not_set", 400)
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.LOGIN_MAX_ATTEMPTS:
                user.failed_login_attempts = 0
                user.locked_until = now + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
            await self.db.commit()
            raise AppError("invalid_credentials", 401)

        user.failed_login_attempts = 0
        user.locked_until = None
        if user.email and not user.email_verified:
            await self.db.commit()
            raise AppError("email_not_verified", 403, {"email": user.email})
        tokens = self.issue_tokens(user)
        await self.db.commit()
        return tokens

    def issue_tokens(self, user: User, *, is_new: bool = False) -> TokenEntity:
        access_ttl = timedelta(minutes=settings.ACCESS_TOKEN_TTL_MINUTES)
        refresh = new_secret_token(48)
        self.refresh_tokens_repository.add(
            RefreshToken(
                user_id=user.id,
                token_hash=sha256_hex(refresh),
                expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_TTL_DAYS),
            )
        )
        return TokenEntity(
            access_token=create_access_token(user.id, access_ttl),
            refresh_token=refresh,
            expires_in=int(access_ttl.total_seconds()),
            user=UsersService.user_model_to_entity(user),
            is_new_user=is_new,
        )

    async def refresh(self, refresh_token: str) -> TokenEntity:
        token = await self.refresh_tokens_repository.get_by_hash(sha256_hex(refresh_token))
        if token is None:
            raise AppError("refresh_invalid", 401)
        if token.revoked_at is not None:
            await self.refresh_tokens_repository.revoke_all(token.user_id, utcnow())
            await self.db.commit()
            raise AppError("refresh_invalid", 401)
        if ensure_aware(token.expires_at) < utcnow():
            raise AppError("refresh_invalid", 401)

        user = await self.users_repository.get_by_id(token.user_id)
        if user is None:
            raise AppError("refresh_invalid", 401)
        token.revoked_at = utcnow()
        tokens = self.issue_tokens(user)
        await self.db.commit()
        return tokens

    async def logout(self, refresh_token: str) -> None:
        await self.refresh_tokens_repository.revoke_by_hash(sha256_hex(refresh_token), utcnow())
        await self.db.commit()
