import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from sqlalchemy import text

from app.database.session import async_session_maker, engine
from app.infrastructure.draw_service import DrawService
from app.infrastructure.notifications_service import NotificationsService
from app.infrastructure.telegram_auth_service import TelegramAuthService
from app.infrastructure.telegram_bot import TelegramApiError, TelegramBot

logger = logging.getLogger(__name__)

DRAW_LOCK_KEY = 0x5348_5952_0001
REMINDER_LOCK_KEY = 0x5348_5952_0002


@asynccontextmanager
async def advisory_lock(key: int) -> AsyncIterator[bool]:
    if engine.dialect.name != "postgresql":
        yield True
        return
    async with engine.connect() as conn:
        acquired = bool((await conn.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": key})).scalar())
        try:
            yield acquired
        finally:
            if acquired:
                await conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": key})


async def run_periodically(name: str, interval_seconds: float, job: Callable[[], Awaitable[None]]) -> None:
    while True:
        try:
            await job()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Background job %s failed", name)
        await asyncio.sleep(interval_seconds)


async def draw_job() -> None:
    async with advisory_lock(DRAW_LOCK_KEY) as acquired:
        if acquired:
            async with async_session_maker() as db:
                await DrawService(db).scheduler_tick()


async def reminders_job() -> None:
    async with advisory_lock(REMINDER_LOCK_KEY) as acquired:
        if acquired:
            async with async_session_maker() as db:
                await NotificationsService(db).send_delivery_reminders()


async def telegram_polling(bot: TelegramBot) -> None:
    offset: int | None = None
    while True:
        try:
            updates = await bot.call(
                "getUpdates", offset=offset, timeout=25, allowed_updates=["message", "callback_query"]
            )
        except asyncio.CancelledError:
            raise
        except TelegramApiError as exc:
            if exc.code == 409:
                logger.error("Telegram: a webhook is set for this bot or another process polls it; retrying in 30 s")
                await asyncio.sleep(30)
            else:
                logger.warning("Telegram getUpdates failed: %s", exc.description)
                await asyncio.sleep(5)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            try:
                async with async_session_maker() as db:
                    await TelegramAuthService(db, bot).handle_update(update)
            except Exception:
                logger.exception("Telegram update %s failed", update.get("update_id"))
