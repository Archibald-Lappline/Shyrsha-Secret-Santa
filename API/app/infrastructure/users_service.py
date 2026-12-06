from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.groups_repository import GroupsRepository
from app.application.wishlists_repository import WishlistsRepository
from app.domain.entities.base import UserProfileEntity
from app.domain.entities.user import AccountDeleteEntity, UserEntity, UserUpdateEntity
from app.domain.models import Membership, User
from app.infrastructure.errors import AppError
from app.infrastructure.media_storage import delete_avatar_file, save_avatar, validate_avatar_url


class UsersService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def update_profile(self, user: User, data: UserUpdateEntity) -> UserEntity:
        fields = data.model_fields_set
        if "first_name" in fields:
            if not data.first_name:
                raise AppError("name_required", 422)
            user.first_name = data.first_name
        if "last_name" in fields:
            user.last_name = data.last_name or None
        old_avatar = user.avatar_url
        if "avatar_url" in fields:
            user.avatar_url = validate_avatar_url(data.avatar_url)
        if "language" in fields and data.language:
            user.language = data.language
        await self.db.commit()
        if user.avatar_url != old_avatar:
            delete_avatar_file(old_avatar)
        await self.db.refresh(user)
        return self.user_model_to_entity(user)

    async def upload_avatar(self, user: User, data: bytes) -> UserEntity:
        old_avatar = user.avatar_url
        user.avatar_url = save_avatar(data)
        await self.db.commit()
        delete_avatar_file(old_avatar)
        await self.db.refresh(user)
        return self.user_model_to_entity(user)

    async def delete_account(self, user: User, data: AccountDeleteEntity) -> None:
        if user.password_hash is not None:
            if not data.password:
                raise AppError("password_incorrect", 403)
            if not user.check_password(data.password):
                raise AppError("password_incorrect", 403)

        groups_repository = GroupsRepository(self.db)
        wishlists_repository = WishlistsRepository(self.db)
        groups = await groups_repository.list_for_user(user.id)

        active = [g.name for g in groups if g.status == "drawn"]
        if active:
            raise AppError("account_in_active_exchange", 409, {"groups": ", ".join(active)})
        organizing = [
            g.name for g in groups if g.status == "open" and g.organizer_id == user.id and len(g.memberships) > 1
        ]
        if organizing:
            raise AppError("account_organizes_groups", 409, {"groups": ", ".join(organizing)})

        for group in groups:
            others = [m for m in group.memberships if m.user_id != user.id]
            if group.organizer_id == user.id:
                if not others:
                    await groups_repository.delete(group)
                    continue
                group.organizer_id = others[0].user_id
            if group.status == "open":
                await groups_repository.delete_member_exceptions(group.id, user.id)
                await wishlists_repository.delete_for_member(group.id, user.id)

        await self.db.execute(delete(Membership).where(Membership.user_id == user.id))
        avatar = user.avatar_url
        await self.db.delete(user)
        await self.db.commit()
        delete_avatar_file(avatar)

    @staticmethod
    def user_model_to_entity(user: User) -> UserEntity:
        return UserEntity(
            id=str(user.id),
            name=user.display_name,
            first_name=user.first_name,
            last_name=user.last_name,
            avatar_url=user.avatar_url,
            language=user.language,
            auth_provider=user.auth_provider,
            contact=user.contact,
            created_at=user.created_at,
        )

    @staticmethod
    def profile_of(user: User | None, user_id=None) -> UserProfileEntity:
        if user is None:
            return UserProfileEntity(id=str(user_id), name="?", avatar_url=None)
        return UserProfileEntity(id=str(user.id), name=user.display_name, avatar_url=user.avatar_url)
