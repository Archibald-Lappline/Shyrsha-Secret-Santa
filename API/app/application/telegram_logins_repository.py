import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import TelegramLogin


class TelegramLoginsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, login_id: uuid.UUID) -> TelegramLogin | None:
        return await self.db.get(TelegramLogin, login_id)

    async def get_by_hash(self, token_hash: str) -> TelegramLogin | None:
        return await self.db.scalar(select(TelegramLogin).where(TelegramLogin.token_hash == token_hash))

    def add(self, login: TelegramLogin) -> None:
        self.db.add(login)

    async def delete_expired(self, before: datetime) -> None:
        await self.db.execute(delete(TelegramLogin).where(TelegramLogin.expires_at < before))
