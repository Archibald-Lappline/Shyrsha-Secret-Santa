import uuid

from fastapi import APIRouter, Response

from app.domain.entities.wishlist import (
    WishlistEntity,
    WishlistItemCreateEntity,
    WishlistItemEntity,
    WishlistItemUpdateEntity,
    WishlistPrefsEntity,
)
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.wishlists_service import WishlistsService

router = APIRouter()


@router.get("/{group_id}/wishlist", response_model=WishlistEntity, summary="My wish list in a group")
async def get_my_wishlist(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> WishlistEntity:
    return await WishlistsService(db).get_mine(group_id, user)


@router.put("/{group_id}/wishlist", response_model=WishlistEntity, summary="Sizes and what not to give")
async def update_preferences(
    group_id: uuid.UUID, data: WishlistPrefsEntity, user: CurrentUser, db: DbSession
) -> WishlistEntity:
    return await WishlistsService(db).update_prefs(group_id, data, user)


@router.post("/{group_id}/wishlist/items", status_code=201, response_model=WishlistItemEntity, summary="Add a wish")
async def add_item(
    group_id: uuid.UUID, data: WishlistItemCreateEntity, user: CurrentUser, db: DbSession
) -> WishlistItemEntity:
    return await WishlistsService(db).add_item(group_id, data, user)


@router.patch("/{group_id}/wishlist/items/{item_id}", response_model=WishlistItemEntity, summary="Edit a wish")
async def update_item(
    group_id: uuid.UUID, item_id: uuid.UUID, data: WishlistItemUpdateEntity, user: CurrentUser, db: DbSession
) -> WishlistItemEntity:
    return await WishlistsService(db).update_item(group_id, item_id, data, user)


@router.delete("/{group_id}/wishlist/items/{item_id}", status_code=204, summary="Remove a wish")
async def delete_item(group_id: uuid.UUID, item_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    await WishlistsService(db).delete_item(group_id, item_id, user)
    return Response(status_code=204)


@router.get(
    "/{group_id}/members/{member_id}/wishlist",
    response_model=WishlistEntity,
    summary="Wish list of my recipient",
    description="Only your own or your recipient's wish list. Anyone else's returns 403.",
)
async def get_member_wishlist(
    group_id: uuid.UUID, member_id: uuid.UUID, user: CurrentUser, db: DbSession
) -> WishlistEntity:
    return await WishlistsService(db).get_member(group_id, member_id, user)
