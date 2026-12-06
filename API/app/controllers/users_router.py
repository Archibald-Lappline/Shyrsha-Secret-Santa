from fastapi import APIRouter, Response, UploadFile

from app.domain.entities.user import AccountDeleteEntity, UserEntity, UserUpdateEntity
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.users_service import UsersService
from app.settings import settings

router = APIRouter()


@router.get("/me", response_model=UserEntity, summary="Current user's profile")
async def get_me(user: CurrentUser) -> UserEntity:
    return UsersService.user_model_to_entity(user)


@router.patch("/me", response_model=UserEntity, summary="Change first/last name, avatar URL or language")
async def update_me(data: UserUpdateEntity, user: CurrentUser, db: DbSession) -> UserEntity:
    return await UsersService(db).update_profile(user, data)


@router.post("/me/avatar", response_model=UserEntity, summary="Upload an avatar (PNG, JPEG, GIF or WebP, up to 2 MB)")
async def upload_avatar(file: UploadFile, user: CurrentUser, db: DbSession) -> UserEntity:
    data = await file.read(settings.AVATAR_MAX_BYTES + 1)
    return await UsersService(db).upload_avatar(user, data)


@router.post(
    "/me/delete",
    status_code=204,
    summary="Delete my account",
    description="Needs the password for accounts that have one. Refused during an exchange in progress, "
    "and while you organize a not-yet-drawn group that others have joined.",
)
async def delete_me(data: AccountDeleteEntity, user: CurrentUser, db: DbSession) -> Response:
    await UsersService(db).delete_account(user, data)
    return Response(status_code=204)
