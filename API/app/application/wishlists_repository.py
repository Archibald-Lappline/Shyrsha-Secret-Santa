import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Wishlist


class WishlistsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, group_id: uuid.UUID, user_id: uuid.UUID) -> Wishlist | None:
        return await self.db.scalar(
            select(Wishlist)
            .where(Wishlist.group_id == group_id, Wishlist.user_id == user_id)
            .execution_options(populate_existing=True)
        )

    async def list_for_group(self, group_id: uuid.UUID) -> list[Wishlist]:
        return list(await self.db.scalars(select(Wishlist).where(Wishlist.group_id == group_id)))

    async def add(self, wishlist: Wishlist) -> Wishlist:
        self.db.add(wishlist)
        await self.db.flush()
        return wishlist

    async def delete_for_member(self, group_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self.db.execute(delete(Wishlist).where(Wishlist.group_id == group_id, Wishlist.user_id == user_id))
