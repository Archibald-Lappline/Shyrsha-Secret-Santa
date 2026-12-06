import asyncio
import json
import logging
import uuid
from collections import defaultdict
from collections.abc import Iterable

from sqlalchemy import select

from app.application.push_subscriptions_repository import PushSubscriptionsRepository
from app.application.users_repository import UsersRepository
from app.database.session import async_session_maker
from app.domain.models import Notification, PushSubscription
from app.infrastructure.notification_templates import render
from app.infrastructure.telegram_bot import get_bot
from app.settings import settings

logger = logging.getLogger(__name__)

_tasks: set[asyncio.Task] = set()


def deliver_later(notification_ids: Iterable[uuid.UUID]) -> None:
    ids = [i for i in notification_ids if i is not None]
    if not ids or not (settings.push_enabled or get_bot()):
        return
    task = asyncio.create_task(_deliver(ids))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def wait_for_deliveries() -> None:
    if _tasks:
        await asyncio.gather(*list(_tasks), return_exceptions=True)


def _link(notification: Notification) -> str:
    base = settings.PUBLIC_WEB_URL.rstrip("/")
    return f"{base}/?group={notification.group_id}" if notification.group_id else base + "/"


async def _deliver(ids: list[uuid.UUID]) -> None:
    try:
        async with async_session_maker() as db:
            notifications = list(await db.scalars(select(Notification).where(Notification.id.in_(ids))))
            if not notifications:
                return
            users = await UsersRepository(db).get_by_ids(n.user_id for n in notifications)
            subscriptions: dict[uuid.UUID, list[PushSubscription]] = defaultdict(list)
            push_repo = PushSubscriptionsRepository(db)
            if settings.push_enabled:
                for sub in await push_repo.for_users(users):
                    subscriptions[sub.user_id].append(sub)

            bot = get_bot()
            for notification in notifications:
                user = users.get(notification.user_id)
                language = user.language if user else "en"
                _, _, title, body = render(notification.kind, notification.params, language)
                payload = json.dumps(
                    {
                        "id": str(notification.id),
                        "type": notification.kind,
                        "groupId": str(notification.group_id) if notification.group_id else None,
                        "title": title,
                        "body": body,
                        "url": _link(notification),
                    }
                )
                for sub in subscriptions.get(notification.user_id, []):
                    if await _web_push(sub, payload) == "gone":
                        await push_repo.delete(sub)
                if bot and user and user.telegram_id:
                    await bot.send_message(user.telegram_id, f"{title}\n{body}\n{_link(notification)}")
            await db.commit()
    except Exception:
        logger.exception("Notification delivery failed")


async def _web_push(sub: PushSubscription, payload: str) -> str:
    from pywebpush import WebPushException, webpush

    def send() -> None:
        webpush(
            subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            data=payload,
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_SUBJECT},
            ttl=86400,
        )

    try:
        await asyncio.to_thread(send)
        return "sent"
    except WebPushException as exc:
        status = exc.response.status_code if exc.response is not None else None
        if status in (404, 410):
            return "gone"
        logger.warning("Web push failed (%s): %s", status, exc)
    except Exception:
        logger.exception("Web push failed")
    return "failed"
