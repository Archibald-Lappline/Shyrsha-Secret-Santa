from fastapi import APIRouter

from app.domain.entities.group import GroupEntity, InvitePreviewEntity, JoinEntity
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.groups_service import GroupsService

router = APIRouter()


@router.post("/join", response_model=GroupEntity, summary="Join by invite code or invite link")
async def join_group(data: JoinEntity, user: CurrentUser, db: DbSession) -> GroupEntity:
    return await GroupsService(db).join(data.code, user)


@router.get("/{code}", response_model=InvitePreviewEntity, summary="What group an invite code leads to")
async def preview_invite(code: str, user: CurrentUser, db: DbSession) -> InvitePreviewEntity:
    return await GroupsService(db).preview_invite(code, user)
