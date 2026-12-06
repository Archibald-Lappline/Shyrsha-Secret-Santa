import uuid
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import User


class UsersRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_ids(self, user_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, User]:
        ids = list(set(user_ids))
        if not ids:
            return {}
        users = await self.db.scalars(select(User).where(User.id.in_(ids)))
        return {u.id: u for u in users}

    async def get_by_email(self, email: str) -> User | None:
        return await self.db.scalar(select(User).where(User.email == email))

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        return await self.db.scalar(select(User).where(User.telegram_id == telegram_id))

    async def add(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user
