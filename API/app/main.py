import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.controllers.auth_router import router as auth_router
from app.controllers.chat_router import router as chat_router
from app.controllers.chat_router import ws_router as chat_ws_router
from app.controllers.draw_router import router as draw_router
from app.controllers.groups_router import router as groups_router
from app.controllers.invites_router import router as invites_router
from app.controllers.notifications_router import router as notifications_router
from app.controllers.push_router import router as push_router
from app.controllers.register_router import router as register_router
from app.controllers.users_router import router as users_router
from app.controllers.wishlists_router import router as wishlists_router
from app.database.session import engine
from app.infrastructure.errors import install_error_handlers
from app.infrastructure.log_redaction import install_log_redaction
from app.infrastructure.notification_dispatcher import wait_for_deliveries
from app.infrastructure.scheduler import draw_job, reminders_job, run_periodically, telegram_polling
from app.infrastructure.telegram_bot import close_bot, get_bot
from app.settings import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks: list[asyncio.Task] = []
    if settings.SCHEDULER_ENABLED:
        tasks.append(asyncio.create_task(run_periodically("draws", settings.SCHEDULER_INTERVAL_SECONDS, draw_job)))
        tasks.append(asyncio.create_task(run_periodically("reminders", settings.REMINDER_INTERVAL_SECONDS, reminders_job)))
    bot = get_bot()
    if bot is not None and settings.TELEGRAM_POLLING:
        tasks.append(asyncio.create_task(telegram_polling(bot)))
    elif bot is None:
        logger.warning("TELEGRAM_BOT_TOKEN is not set: Telegram sign-in is disabled")
    if settings.EMAIL_BACKEND == "console":
        logger.warning("EMAIL_BACKEND=console: emails are NOT sent, confirmation codes are only printed here")
    yield
    for task in tasks:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
    await wait_for_deliveries()
    await close_bot()
    await engine.dispose()


def start_app() -> FastAPI:
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    install_log_redaction()
    api_app = FastAPI(title="Shyrsha API", version="1.0.0", lifespan=lifespan)

    api_app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_error_handlers(api_app)

    prefix = settings.PREFIX
    api_app.include_router(register_router, prefix=f"{prefix}/register", tags=["register"])
    api_app.include_router(auth_router, prefix=f"{prefix}/auth", tags=["auth"])
    api_app.include_router(users_router, prefix=f"{prefix}/users", tags=["users"])
    api_app.include_router(wishlists_router, prefix=f"{prefix}/groups", tags=["wishlists"])
    api_app.include_router(draw_router, prefix=f"{prefix}/groups", tags=["draw"])
    api_app.include_router(groups_router, prefix=f"{prefix}/groups", tags=["groups"])
    api_app.include_router(invites_router, prefix=f"{prefix}/invites", tags=["invites"])
    api_app.include_router(chat_router, prefix=f"{prefix}/pairs", tags=["chat"])
    api_app.include_router(chat_ws_router, tags=["chat"])
    api_app.include_router(notifications_router, prefix=f"{prefix}/notifications", tags=["notifications"])
    api_app.include_router(push_router, prefix=f"{prefix}/push", tags=["push"])

    media = Path(settings.MEDIA_ROOT)
    media.mkdir(parents=True, exist_ok=True)
    api_app.mount(settings.MEDIA_URL, StaticFiles(directory=media), name="media")

    @api_app.get("/health", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return api_app


app = start_app()


@app.get("/")
async def root():
    return {"message": "Shyrsha API", "docs": "/docs"}
