import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Notification


class NotificationsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, notification_id: uuid.UUID) -> Notification | None:
        return await self.db.get(Notification, notification_id)

    async def get_by_dedupe_key(self, key: str) -> Notification | None:
        return await self.db.scalar(select(Notification).where(Notification.dedupe_key == key))

    def add(self, notification: Notification) -> None:
        self.db.add(notification)

    async def list_for_user(self, user_id: uuid.UUID, *, unread_only: bool, offset: int, limit: int) -> list[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.read_at.is_(None))
        rows = await self.db.scalars(stmt.order_by(Notification.created_at.desc()).offset(offset).limit(limit))
        return list(rows)

    async def unread_count(self, user_id: uuid.UUID) -> int:
        count = await self.db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        )
        return count or 0

    async def mark_all_read(self, user_id: uuid.UUID, now: datetime) -> None:
        await self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
            .values(read_at=now)
        )
