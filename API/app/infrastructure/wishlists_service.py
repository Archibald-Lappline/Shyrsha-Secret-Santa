import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.wishlists_repository import WishlistsRepository
from app.domain.entities.wishlist import (
    WishlistEntity,
    WishlistItemCreateEntity,
    WishlistItemEntity,
    WishlistItemUpdateEntity,
    WishlistPrefsEntity,
)
from app.domain.models import User, Wishlist, WishlistItem
from app.domain.models.base import utcnow
from app.infrastructure.draw_service import DrawService
from app.infrastructure.errors import AppError
from app.infrastructure.groups_service import GroupsService
from app.settings import settings


class WishlistsService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.wishlists_repository = WishlistsRepository(db)
        self.groups_service = GroupsService(db)

    async def _own(self, group_id: uuid.UUID, user: User) -> Wishlist:
        group = await self.groups_service.load_for_member(group_id, user)
        self.groups_service.require_not_closed(group)
        wishlist = await self.wishlists_repository.get(group_id, user.id)
        if wishlist is None:
            wishlist = await self.wishlists_repository.add(Wishlist(group_id=group_id, user_id=user.id, items=[]))
        return wishlist

    async def get_mine(self, group_id: uuid.UUID, user: User) -> WishlistEntity:
        await self.groups_service.load_for_member(group_id, user)
        return self.to_entity(group_id, user.id, await self.wishlists_repository.get(group_id, user.id))

    async def get_member(self, group_id: uuid.UUID, member_id: uuid.UUID, user: User) -> WishlistEntity:
        await self.groups_service.load_for_member(group_id, user)
        if member_id != user.id and not await DrawService(self.db).is_giver_of(group_id, user.id, member_id):
            raise AppError("wishlist_forbidden", 403)
        return self.to_entity(group_id, member_id, await self.wishlists_repository.get(group_id, member_id))

    async def update_prefs(self, group_id: uuid.UUID, data: WishlistPrefsEntity, user: User) -> WishlistEntity:
        wishlist = await self._own(group_id, user)
        wishlist.sizes = data.sizes.strip()
        wishlist.do_not_give = data.do_not_give.strip()
        wishlist.updated_at = utcnow()
        await self.db.commit()
        return self.to_entity(group_id, user.id, await self.wishlists_repository.get(group_id, user.id))

    async def add_item(self, group_id: uuid.UUID, data: WishlistItemCreateEntity, user: User) -> WishlistItemEntity:
        wishlist = await self._own(group_id, user)
        if len(wishlist.items) >= settings.MAX_WISHLIST_ITEMS:
            raise AppError("wishlist_too_many_items", 422, {"max": settings.MAX_WISHLIST_ITEMS})
        item = WishlistItem(
            name=data.name,
            comment=data.comment.strip(),
            link=data.link,
            position=max((i.position for i in wishlist.items), default=-1) + 1,
        )
        wishlist.items.append(item)
        wishlist.updated_at = utcnow()
        await self.db.commit()
        return self.item_to_entity(item)

    async def update_item(
        self, group_id: uuid.UUID, item_id: uuid.UUID, data: WishlistItemUpdateEntity, user: User
    ) -> WishlistItemEntity:
        wishlist = await self._own(group_id, user)
        item = next((i for i in wishlist.items if i.id == item_id), None)
        if item is None:
            raise AppError("wishlist_item_not_found", 404)
        if data.name is not None:
            item.name = data.name
        if data.comment is not None:
            item.comment = data.comment.strip()
        if data.link is not None:
            item.link = data.link
        wishlist.updated_at = utcnow()
        await self.db.commit()
        return self.item_to_entity(item)

    async def delete_item(self, group_id: uuid.UUID, item_id: uuid.UUID, user: User) -> None:
        wishlist = await self._own(group_id, user)
        item = next((i for i in wishlist.items if i.id == item_id), None)
        if item is None:
            raise AppError("wishlist_item_not_found", 404)
        wishlist.items.remove(item)
        wishlist.updated_at = utcnow()
        await self.db.commit()

    @staticmethod
    def item_to_entity(item: WishlistItem) -> WishlistItemEntity:
        return WishlistItemEntity(id=str(item.id), name=item.name, comment=item.comment, link=item.link)

    @classmethod
    def to_entity(cls, group_id: uuid.UUID, user_id: uuid.UUID, wishlist: Wishlist | None) -> WishlistEntity:
        if wishlist is None:
            return WishlistEntity(
                user_id=str(user_id), group_id=str(group_id), items=[], sizes="", do_not_give="", updated_at=None
            )
        return WishlistEntity(
            user_id=str(user_id),
            group_id=str(group_id),
            items=[cls.item_to_entity(i) for i in wishlist.items],
            sizes=wishlist.sizes,
            do_not_give=wishlist.do_not_give,
            updated_at=wishlist.updated_at,
        )
