import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Message


class MessagesRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def add(self, message: Message) -> None:
        self.db.add(message)

    async def page(self, pair_id: uuid.UUID, before: datetime | None, limit: int) -> tuple[list[Message], bool]:
        stmt = select(Message).where(Message.pair_id == pair_id)
        if before is not None:
            stmt = stmt.where(Message.created_at < before)
        rows = list(await self.db.scalars(stmt.order_by(Message.created_at.desc()).limit(limit + 1)))
        return list(reversed(rows[:limit])), len(rows) > limit

    async def unread_count(self, pair_id: uuid.UUID, reader_role: str) -> int:
        count = await self.db.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.pair_id == pair_id, Message.sender_role != reader_role, Message.read_at.is_(None))
        )
        return count or 0

    async def mark_read(self, pair_id: uuid.UUID, reader_role: str, now: datetime) -> int:
        result = await self.db.execute(
            update(Message)
            .where(Message.pair_id == pair_id, Message.sender_role != reader_role, Message.read_at.is_(None))
            .values(read_at=now)
        )
        return result.rowcount or 0
