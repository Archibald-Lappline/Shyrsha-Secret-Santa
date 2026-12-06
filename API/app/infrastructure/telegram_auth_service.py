import logging
import secrets
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.telegram_logins_repository import TelegramLoginsRepository
from app.application.users_repository import UsersRepository
from app.domain.entities.auth import TelegramConfigEntity, TelegramStartEntity, TelegramStatusEntity
from app.domain.models import TelegramLogin, User
from app.domain.models.base import ensure_aware, utcnow
from app.infrastructure.auth_service import AuthService
from app.infrastructure.errors import AppError
from app.infrastructure.media_storage import save_avatar
from app.infrastructure.security import sha256_hex
from app.infrastructure.telegram_bot import TelegramApiError, TelegramBot, get_bot
from app.settings import settings

logger = logging.getLogger(__name__)

CALLBACK_PREFIX = "tl"

TEXTS: dict[str, dict[str, str]] = {
    "hello": {
        "en": "Hi! This is the Shyrsha bot. To sign in, press \"Sign in with Telegram\" on the website.",
        "ru": "Привет! Это бот Shyrsha. Чтобы войти, нажмите «Войти через Telegram» на сайте.",
        "kk": "Сәлем! Бұл Shyrsha боты. Кіру үшін сайттағы «Telegram арқылы кіру» батырмасын басыңыз.",
    },
    "confirm": {
        "en": "Sign in to Shyrsha?\n\nCode: {code}\nIt must match the code on the website. "
        "If you didn't start signing in, press Cancel.",
        "ru": "Войти в Shyrsha?\n\nКод: {code}\nОн должен совпадать с кодом на сайте. "
        "Если вы не начинали вход, нажмите «Отмена».",
        "kk": "Shyrsha-ға кіресіз бе?\n\nКод: {code}\nОл сайттағы кодпен сәйкес болуы керек. "
        "Егер кіруді бастамасаңыз, «Бас тарту» батырмасын басыңыз.",
    },
    "btn_ok": {"en": "✅ Sign in", "ru": "✅ Войти", "kk": "✅ Кіру"},
    "btn_cancel": {"en": "Cancel", "ru": "Отмена", "kk": "Бас тарту"},
    "done": {
        "en": "Done! Go back to the website: you're signed in.",
        "ru": "Готово! Вернитесь на сайт — вход выполнен.",
        "kk": "Дайын! Сайтқа оралыңыз — сіз кірдіңіз.",
    },
    "cancelled": {"en": "Sign-in cancelled.", "ru": "Вход отменён.", "kk": "Кіру тоқтатылды."},
    "expired": {
        "en": "This sign-in link has expired. Start again on the website.",
        "ru": "Ссылка для входа устарела. Начните заново на сайте.",
        "kk": "Кіру сілтемесінің мерзімі өтті. Сайтта қайта бастаңыз.",
    },
}


def telegram_language(code: str | None) -> str:
    code = (code or "").lower()
    for lang in ("ru", "kk"):
        if code.startswith(lang):
            return lang
    return "en"


def text(key: str, lang: str, **params: Any) -> str:
    entry = TEXTS[key]
    return (entry.get(lang) or entry["en"]).format(**params)


class TelegramAuthService:
    def __init__(self, db: AsyncSession, bot: TelegramBot | None = None):
        self.db = db
        self.bot = bot or get_bot()
        self.logins_repository = TelegramLoginsRepository(db)
        self.users_repository = UsersRepository(db)

    def _require_bot(self) -> TelegramBot:
        if self.bot is None:
            raise AppError("telegram_not_configured", 503)
        return self.bot

    async def config(self) -> TelegramConfigEntity:
        if self.bot is None:
            return TelegramConfigEntity(enabled=False, bot_username=None)
        try:
            return TelegramConfigEntity(enabled=True, bot_username=await self.bot.username())
        except TelegramApiError:
            logger.warning("Telegram getMe failed: check TELEGRAM_BOT_TOKEN")
            return TelegramConfigEntity(enabled=False, bot_username=None)

    async def start(self, language: str) -> TelegramStartEntity:
        bot = self._require_bot()
        try:
            username = await bot.username()
        except TelegramApiError as exc:
            raise AppError("telegram_not_configured", 503) from exc

        now = utcnow()
        await self.logins_repository.delete_expired(now - timedelta(hours=1))
        token = secrets.token_urlsafe(24)
        code = f"{secrets.randbelow(10_000):04d}"
        self.logins_repository.add(
            TelegramLogin(
                token_hash=sha256_hex(token),
                code=code,
                language=language,
                expires_at=now + timedelta(seconds=settings.TELEGRAM_LOGIN_TTL_SECONDS),
            )
        )
        await self.db.commit()
        return TelegramStartEntity(
            token=token,
            code=code,
            bot_url=f"https://t.me/{username}?start={token}",
            expires_in=settings.TELEGRAM_LOGIN_TTL_SECONDS,
        )

    async def status(self, token: str) -> TelegramStatusEntity:
        login = await self.logins_repository.get_by_hash(sha256_hex(token))
        if login is None or login.status == "consumed":
            return TelegramStatusEntity(status="expired")
        if login.status == "cancelled":
            return TelegramStatusEntity(status="cancelled")
        if login.status == "pending":
            if ensure_aware(login.expires_at) < utcnow():
                return TelegramStatusEntity(status="expired")
            return TelegramStatusEntity(status="pending")

        user = await self.users_repository.get_by_id(login.user_id) if login.user_id else None
        if user is None:
            return TelegramStatusEntity(status="expired")
        login.status = "consumed"
        tokens = AuthService(self.db).issue_tokens(user, is_new=login.is_new_user)
        await self.db.commit()
        return TelegramStatusEntity(status="confirmed", auth=tokens)

    async def handle_update(self, update: dict[str, Any]) -> None:
        if "callback_query" in update:
            await self._on_callback(update["callback_query"])
            return
        message = update.get("message") or {}
        if message.get("chat", {}).get("type") != "private":
            return
        content = (message.get("text") or "").strip()
        if content.startswith("/start"):
            await self._on_start(message, content)

    async def _on_start(self, message: dict[str, Any], content: str) -> None:
        bot = self._require_bot()
        sender = message.get("from") or {}
        chat_id = message["chat"]["id"]
        lang = telegram_language(sender.get("language_code"))
        parts = content.split(maxsplit=1)
        if len(parts) < 2:
            await bot.send_message(chat_id, text("hello", lang))
            return

        login = await self.logins_repository.get_by_hash(sha256_hex(parts[1].strip()))
        if login is None or login.status != "pending" or ensure_aware(login.expires_at) < utcnow():
            await bot.send_message(chat_id, text("expired", lang))
            return

        login.telegram_chat_id = chat_id
        await self.db.commit()
        lang = login.language or lang
        await bot.send_message(
            chat_id,
            text("confirm", lang, code=login.code),
            reply_markup={
                "inline_keyboard": [
                    [
                        {"text": text("btn_ok", lang), "callback_data": f"{CALLBACK_PREFIX}:{login.id.hex}:ok"},
                        {"text": text("btn_cancel", lang), "callback_data": f"{CALLBACK_PREFIX}:{login.id.hex}:no"},
                    ]
                ]
            },
        )

    async def _on_callback(self, callback: dict[str, Any]) -> None:
        bot = self._require_bot()
        prefix, _, rest = (callback.get("data") or "").partition(":")
        login_hex, _, action = rest.partition(":")
        if prefix != CALLBACK_PREFIX:
            return
        sender = callback.get("from") or {}
        message = callback.get("message") or {}
        chat_id = message.get("chat", {}).get("id")
        lang = telegram_language(sender.get("language_code"))

        try:
            login = await self.logins_repository.get(uuid.UUID(hex=login_hex))
        except ValueError:
            login = None
        valid = (
            login is not None
            and login.status == "pending"
            and login.telegram_chat_id == chat_id
            and ensure_aware(login.expires_at) >= utcnow()
        )
        if valid:
            lang = login.language or lang
        reply = text("expired", lang)
        if valid and action == "ok":
            user, is_new = await self._find_or_create_user(sender, login.language)
            login.user_id = user.id
            login.is_new_user = is_new
            login.status = "confirmed"
            await self.db.commit()
            reply = text("done", lang)
        elif valid:
            login.status = "cancelled"
            await self.db.commit()
            reply = text("cancelled", lang)

        try:
            await bot.call("answerCallbackQuery", callback_query_id=callback["id"])
            if chat_id is not None and message.get("message_id"):
                await bot.call("editMessageText", chat_id=chat_id, message_id=message["message_id"], text=reply)
        except TelegramApiError as exc:
            logger.info("Could not update the Telegram sign-in message: %s", exc.description)

    async def _find_or_create_user(self, sender: dict[str, Any], language: str) -> tuple[User, bool]:
        telegram_id = int(sender["id"])
        username = sender.get("username")
        user = await self.users_repository.get_by_telegram_id(telegram_id)
        if user is not None:
            if username and user.telegram_username != username:
                user.telegram_username = username
            return user, False

        first_name = str(sender.get("first_name") or "").strip()
        last_name = str(sender.get("last_name") or "").strip()
        user = User(
            first_name=(first_name or username or "Telegram")[:80],
            last_name=last_name[:80] or None,
            telegram_id=telegram_id,
            telegram_username=username,
            language=language,
        )
        photo = await self._require_bot().profile_photo(telegram_id, settings.AVATAR_MAX_BYTES)
        if photo:
            try:
                user.avatar_url = save_avatar(photo)
            except AppError:
                pass
        await self.users_repository.add(user)
        return user, True
