import uuid

from fastapi import APIRouter, Response

from app.domain.entities.group import (
    ExceptionCreateEntity,
    ExceptionEntity,
    GroupCreateEntity,
    GroupEntity,
    GroupSummaryEntity,
    GroupUpdateEntity,
)
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.groups_service import GroupsService

router = APIRouter()


@router.post("", status_code=201, response_model=GroupEntity, summary="Create a group (the organizer joins it)")
async def create_group(data: GroupCreateEntity, user: CurrentUser, db: DbSession) -> GroupEntity:
    return await GroupsService(db).create(data, user)


@router.get("", response_model=list[GroupSummaryEntity], summary="My groups")
async def list_groups(user: CurrentUser, db: DbSession) -> list[GroupSummaryEntity]:
    return await GroupsService(db).list_for_user(user)


@router.get("/{group_id}", response_model=GroupEntity, summary="A group I'm in")
async def get_group(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> GroupEntity:
    return await GroupsService(db).get(group_id, user)


@router.patch("/{group_id}", response_model=GroupEntity, summary="Edit the group (organizer, before the draw)")
async def update_group(group_id: uuid.UUID, data: GroupUpdateEntity, user: CurrentUser, db: DbSession) -> GroupEntity:
    return await GroupsService(db).update(group_id, data, user)


@router.delete("/{group_id}", status_code=204, summary="Delete the group (organizer, before the draw)")
async def delete_group(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    await GroupsService(db).delete(group_id, user)
    return Response(status_code=204)


@router.post("/{group_id}/invite-code", response_model=GroupEntity, summary="New invite code; the old link stops working")
async def regenerate_invite_code(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> GroupEntity:
    return await GroupsService(db).regenerate_invite_code(group_id, user)


@router.delete("/{group_id}/members/me", status_code=204, summary="Leave the group (before the draw)")
async def leave_group(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    await GroupsService(db).leave(group_id, user)
    return Response(status_code=204)


@router.delete("/{group_id}/members/{member_id}", status_code=204, summary="Remove a participant (organizer)")
async def remove_participant(group_id: uuid.UUID, member_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    await GroupsService(db).remove_participant(group_id, member_id, user)
    return Response(status_code=204)


@router.post("/{group_id}/exceptions", status_code=201, response_model=ExceptionEntity, summary="Forbid a pair (organizer)")
async def add_exception(
    group_id: uuid.UUID, data: ExceptionCreateEntity, user: CurrentUser, db: DbSession
) -> ExceptionEntity:
    return await GroupsService(db).add_exception(group_id, data, user)


@router.delete("/{group_id}/exceptions/{exception_id}", status_code=204, summary="Remove an exception (organizer)")
async def delete_exception(group_id: uuid.UUID, exception_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    await GroupsService(db).delete_exception(group_id, exception_id, user)
    return Response(status_code=204)
