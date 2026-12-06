import uuid
from collections.abc import Iterable

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import PushSubscription


class PushSubscriptionsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_endpoint(self, endpoint: str) -> PushSubscription | None:
        return await self.db.scalar(select(PushSubscription).where(PushSubscription.endpoint == endpoint))

    async def for_users(self, user_ids: Iterable[uuid.UUID]) -> list[PushSubscription]:
        ids = list(set(user_ids))
        if not ids:
            return []
        return list(await self.db.scalars(select(PushSubscription).where(PushSubscription.user_id.in_(ids))))

    def add(self, subscription: PushSubscription) -> None:
        self.db.add(subscription)

    async def delete(self, subscription: PushSubscription) -> None:
        await self.db.delete(subscription)

    async def delete_for_user(self, endpoint: str, user_id: uuid.UUID) -> None:
        await self.db.execute(
            delete(PushSubscription).where(PushSubscription.endpoint == endpoint, PushSubscription.user_id == user_id)
        )
