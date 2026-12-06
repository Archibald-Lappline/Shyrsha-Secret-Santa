import uuid
from collections.abc import Iterable
from datetime import timedelta
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.groups_repository import GroupsRepository
from app.application.notifications_repository import NotificationsRepository
from app.application.push_subscriptions_repository import PushSubscriptionsRepository
from app.domain.entities.notification import (
    NotificationEntity,
    NotificationPageEntity,
    PushConfigEntity,
    PushSubscriptionEntity,
)
from app.domain.models import Group, Notification, PushSubscription, User
from app.domain.models.base import ensure_aware, utcnow
from app.infrastructure.errors import AppError
from app.infrastructure.notification_dispatcher import deliver_later
from app.infrastructure.notification_templates import render
from app.settings import settings


class NotificationsService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.notifications_repository = NotificationsRepository(db)
        self.push_repository = PushSubscriptionsRepository(db)

    async def _create(
        self, *, user_id: uuid.UUID, group_id: uuid.UUID | None, kind: str, params: dict[str, Any], dedupe_key: str | None
    ) -> Notification | None:
        if dedupe_key and await self.notifications_repository.get_by_dedupe_key(dedupe_key):
            return None
        notification = Notification(
            user_id=user_id, group_id=group_id, kind=kind, params=params, dedupe_key=dedupe_key, created_at=utcnow()
        )
        try:
            async with self.db.begin_nested():
                self.notifications_repository.add(notification)
        except IntegrityError:
            return None
        return notification

    async def _commit_and_deliver(self, created: Iterable[Notification | None]) -> None:
        created = [n for n in created if n is not None]
        await self.db.commit()
        deliver_later(n.id for n in created)

    async def notify_group(self, group: Group, kind: str, user_ids: Iterable[uuid.UUID]) -> None:
        created = [
            await self._create(
                user_id=uid,
                group_id=group.id,
                kind=kind,
                params={"group": group.name},
                dedupe_key=f"{kind}:{group.id}:{uid}",
            )
            for uid in user_ids
        ]
        await self._commit_and_deliver(created)

    async def notify_draw_failed(self, group: Group, reason: str, reason_params: dict[str, Any]) -> None:
        created = await self._create(
            user_id=group.organizer_id,
            group_id=group.id,
            kind="draw_failed",
            params={"group": group.name, "reason": reason, "reasonParams": reason_params},
            dedupe_key=f"draw_failed:{group.id}:{settings.today().isoformat()}",
        )
        await self._commit_and_deliver([created])

    async def notify_message(self, group: Group, user_id: uuid.UUID, from_role: str) -> None:
        key = f"message:{group.id}:{user_id}:{from_role}"
        params = {"group": group.name, "fromRole": from_role, "count": 1}
        existing = await self.notifications_repository.get_by_dedupe_key(key)
        if existing is None:
            created = await self._create(user_id=user_id, group_id=group.id, kind="message", params=params, dedupe_key=key)
            if created is not None:
                await self._commit_and_deliver([created])
                return
            existing = await self.notifications_repository.get_by_dedupe_key(key)
            if existing is None:
                return

        now = utcnow()
        was_read = existing.read_at is not None
        last = ensure_aware(existing.created_at)
        existing.params = {**params, "count": 1 if was_read else int(existing.params.get("count", 1)) + 1}
        existing.read_at = None
        existing.created_at = now
        push_again = was_read or (now - last).total_seconds() > settings.MESSAGE_PUSH_COOLDOWN_SECONDS
        await self._commit_and_deliver([existing] if push_again else [])

    async def send_delivery_reminders(self) -> None:
        today = settings.today()
        remind_on = {settings.REMINDER_DAYS_BEFORE, 1, 0}
        groups = await GroupsRepository(self.db).upcoming_deliveries(
            today, today + timedelta(days=settings.REMINDER_DAYS_BEFORE)
        )
        created = []
        for group in groups:
            days_left = (group.delivery_date - today).days
            if days_left not in remind_on:
                continue
            for uid in group.member_ids:
                created.append(
                    await self._create(
                        user_id=uid,
                        group_id=group.id,
                        kind="delivery",
                        params={"group": group.name, "days": days_left},
                        dedupe_key=f"delivery:{group.id}:{uid}:{group.delivery_date.isoformat()}:{days_left}",
                    )
                )
        await self._commit_and_deliver(created)

    async def list(self, user: User, language: str, *, unread_only: bool, offset: int, limit: int) -> NotificationPageEntity:
        rows = await self.notifications_repository.list_for_user(user.id, unread_only=unread_only, offset=offset, limit=limit)
        return NotificationPageEntity(
            items=[self.to_entity(n, language) for n in rows],
            unread_count=await self.notifications_repository.unread_count(user.id),
        )

    async def unread_count(self, user: User) -> int:
        return await self.notifications_repository.unread_count(user.id)

    async def read_all(self, user: User) -> None:
        await self.notifications_repository.mark_all_read(user.id, utcnow())
        await self.db.commit()

    async def read_one(self, notification_id: uuid.UUID, user: User) -> None:
        notification = await self.notifications_repository.get(notification_id)
        if notification is None or notification.user_id != user.id:
            raise AppError("notification_not_found", 404)
        if notification.read_at is None:
            notification.read_at = utcnow()
            await self.db.commit()

    @staticmethod
    def to_entity(notification: Notification, language: str) -> NotificationEntity:
        title_key, body_key, title, body = render(notification.kind, notification.params, language)
        params = notification.params or {}
        return NotificationEntity(
            id=str(notification.id),
            type=notification.kind,
            group_id=str(notification.group_id) if notification.group_id else None,
            group_name=params.get("group"),
            days_left=params.get("days"),
            title_key=title_key,
            body_key=body_key,
            title=title,
            body=body,
            params=params,
            read=notification.read_at is not None,
            created_at=notification.created_at,
        )

    @staticmethod
    def push_config() -> PushConfigEntity:
        return PushConfigEntity(enabled=settings.push_enabled, vapid_public_key=settings.VAPID_PUBLIC_KEY)

    async def subscribe(self, data: PushSubscriptionEntity, user: User) -> PushConfigEntity:
        if not settings.push_enabled:
            raise AppError("push_not_configured", 503)
        existing = await self.push_repository.get_by_endpoint(data.endpoint)
        if existing is None:
            self.push_repository.add(
                PushSubscription(user_id=user.id, endpoint=data.endpoint, p256dh=data.keys.p256dh, auth=data.keys.auth)
            )
        else:
            existing.user_id = user.id
            existing.p256dh = data.keys.p256dh
            existing.auth = data.keys.auth
        await self.db.commit()
        return self.push_config()

    async def unsubscribe(self, endpoint: str, user: User) -> None:
        await self.push_repository.delete_for_user(endpoint, user.id)
        await self.db.commit()
