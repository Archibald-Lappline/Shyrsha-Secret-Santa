import re
import secrets
import uuid
from datetime import date
from urllib.parse import parse_qs, urlparse

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.groups_repository import GroupsRepository
from app.application.users_repository import UsersRepository
from app.application.wishlists_repository import WishlistsRepository
from app.domain.entities.group import (
    ExceptionCreateEntity,
    ExceptionEntity,
    GroupCreateEntity,
    GroupEntity,
    GroupSummaryEntity,
    GroupUpdateEntity,
    InvitePreviewEntity,
    MemberEntity,
)
from app.domain.models import ExceptionPair, Group, Membership, User
from app.infrastructure.errors import AppError
from app.settings import settings

INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
INVITE_LENGTH = 8


def extract_invite_code(raw: str) -> str:
    value = raw.strip()
    if value.lower().startswith(("http://", "https://")):
        invite = parse_qs(urlparse(value).query).get("invite")
        if invite and invite[0].strip():
            return invite[0].strip().upper()
    match = re.search(r"invite=([A-Za-z0-9]+)", value, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    return value.upper()


def invite_url(code: str) -> str:
    return f"{settings.PUBLIC_WEB_URL.rstrip('/')}/?invite={code}"


def ordered_pair(a: uuid.UUID, b: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    return (a, b) if str(a) < str(b) else (b, a)


class GroupsService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.groups_repository = GroupsRepository(db)
        self.wishlists_repository = WishlistsRepository(db)
        self.users_repository = UsersRepository(db)

    async def load(self, group_id: uuid.UUID, *, for_update: bool = False) -> Group:
        group = await self.groups_repository.get(group_id, for_update=for_update)
        if group is None:
            raise AppError("group_not_found", 404)
        return group

    async def load_for_member(self, group_id: uuid.UUID, user: User, *, for_update: bool = False) -> Group:
        group = await self.load(group_id, for_update=for_update)
        self.require_member(group, user.id)
        return group

    @staticmethod
    def require_member(group: Group, user_id: uuid.UUID) -> None:
        if user_id not in group.member_ids:
            raise AppError("not_group_member", 403)

    @classmethod
    def require_organizer(cls, group: Group, user_id: uuid.UUID) -> None:
        cls.require_member(group, user_id)
        if group.organizer_id != user_id:
            raise AppError("organizer_only", 403)

    @staticmethod
    def require_open(group: Group) -> None:
        if group.status != "open":
            raise AppError("group_not_open", 409)

    @staticmethod
    def require_not_closed(group: Group) -> None:
        if group.status == "closed":
            raise AppError("group_closed", 409)

    @staticmethod
    def validate_dates(draw_date: date, delivery_date: date, *, check_past: bool) -> None:
        if delivery_date < draw_date or (check_past and draw_date < settings.today()):
            raise AppError("dates_invalid", 422)

    async def _unique_invite_code(self) -> str:
        for _ in range(10):
            code = "".join(secrets.choice(INVITE_ALPHABET) for _ in range(INVITE_LENGTH))
            if not await self.groups_repository.invite_code_exists(code):
                return code
        raise AppError("internal_error", 500)

    async def create(self, data: GroupCreateEntity, user: User) -> GroupEntity:
        self.validate_dates(data.draw_date, data.delivery_date, check_past=True)
        group = Group(
            id=uuid.uuid4(),
            name=data.name,
            budget=data.budget,
            currency=data.currency,
            draw_date=data.draw_date,
            delivery_date=data.delivery_date,
            invite_code=await self._unique_invite_code(),
            organizer_id=user.id,
            memberships=[],
            exceptions=[],
        )
        group.memberships.append(Membership(user_id=user.id))
        self.groups_repository.add(group)
        await self.db.commit()
        return await self.to_entity(await self.load(group.id), user.id)

    async def list_for_user(self, user: User) -> list[GroupSummaryEntity]:
        return [self.to_summary(g, user.id) for g in await self.groups_repository.list_for_user(user.id)]

    async def get(self, group_id: uuid.UUID, user: User) -> GroupEntity:
        return await self.to_entity(await self.load_for_member(group_id, user), user.id)

    async def update(self, group_id: uuid.UUID, data: GroupUpdateEntity, user: User) -> GroupEntity:
        group = await self.load(group_id, for_update=True)
        self.require_organizer(group, user.id)
        self.require_open(group)
        fields = data.model_fields_set
        draw_date = data.draw_date if "draw_date" in fields and data.draw_date else group.draw_date
        delivery_date = data.delivery_date if "delivery_date" in fields and data.delivery_date else group.delivery_date
        self.validate_dates(draw_date, delivery_date, check_past=draw_date != group.draw_date)
        group.draw_date, group.delivery_date = draw_date, delivery_date
        if data.name:
            group.name = data.name
        if data.budget is not None:
            group.budget = data.budget
        if data.currency:
            group.currency = data.currency
        await self.db.commit()
        return await self.to_entity(await self.load(group_id), user.id)

    async def delete(self, group_id: uuid.UUID, user: User) -> None:
        group = await self.load(group_id, for_update=True)
        self.require_organizer(group, user.id)
        self.require_open(group)
        await self.groups_repository.delete(group)
        await self.db.commit()

    async def regenerate_invite_code(self, group_id: uuid.UUID, user: User) -> GroupEntity:
        group = await self.load(group_id, for_update=True)
        self.require_organizer(group, user.id)
        group.invite_code = await self._unique_invite_code()
        await self.db.commit()
        return await self.to_entity(group, user.id)

    async def _remove_member(self, group: Group, user_id: uuid.UUID) -> None:
        membership = next((m for m in group.memberships if m.user_id == user_id), None)
        if membership is None:
            raise AppError("member_not_found", 404)
        group.memberships.remove(membership)
        await self.groups_repository.delete_member_exceptions(group.id, user_id)
        await self.wishlists_repository.delete_for_member(group.id, user_id)

    async def leave(self, group_id: uuid.UUID, user: User) -> None:
        group = await self.load_for_member(group_id, user, for_update=True)
        if group.organizer_id == user.id:
            raise AppError("organizer_cannot_leave", 409)
        self.require_open(group)
        await self._remove_member(group, user.id)
        await self.db.commit()

    async def remove_participant(self, group_id: uuid.UUID, member_id: uuid.UUID, user: User) -> None:
        group = await self.load(group_id, for_update=True)
        self.require_organizer(group, user.id)
        self.require_open(group)
        if member_id == user.id:
            raise AppError("organizer_cannot_leave", 409)
        await self._remove_member(group, member_id)
        await self.db.commit()

    async def join(self, raw_code: str, user: User) -> GroupEntity:
        group = await self.groups_repository.get_by_invite_code(extract_invite_code(raw_code), for_update=True)
        if group is None:
            raise AppError("invite_invalid", 404)
        if user.id in group.member_ids:
            raise AppError("already_member", 409, {"groupId": str(group.id)})
        if group.status != "open":
            raise AppError("join_after_draw", 409)
        if len(group.memberships) >= settings.MAX_MEMBERS_PER_GROUP:
            raise AppError("group_full", 409, {"max": settings.MAX_MEMBERS_PER_GROUP})
        group.memberships.append(Membership(group_id=group.id, user_id=user.id))
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise AppError("already_member", 409, {"groupId": str(group.id)}) from exc
        return await self.to_entity(await self.load(group.id), user.id)

    async def preview_invite(self, raw_code: str, user: User) -> InvitePreviewEntity:
        group = await self.groups_repository.get_by_invite_code(extract_invite_code(raw_code))
        if group is None:
            raise AppError("invite_invalid", 404)
        organizer = await self.users_repository.get_by_id(group.organizer_id)
        return InvitePreviewEntity(
            group_id=str(group.id),
            name=group.name,
            organizer_name=organizer.display_name if organizer else None,
            member_count=len(group.memberships),
            budget=float(group.budget),
            currency=group.currency,
            draw_date=group.draw_date,
            delivery_date=group.delivery_date,
            status=group.status,
            already_member=user.id in group.member_ids,
        )

    async def add_exception(self, group_id: uuid.UUID, data: ExceptionCreateEntity, user: User) -> ExceptionEntity:
        group = await self.load(group_id, for_update=True)
        self.require_organizer(group, user.id)
        self.require_open(group)
        members = set(group.member_ids)
        if data.user_a_id == data.user_b_id or data.user_a_id not in members or data.user_b_id not in members:
            raise AppError("exception_invalid", 422)
        user_a, user_b = ordered_pair(data.user_a_id, data.user_b_id)
        if any(e.user_a_id == user_a and e.user_b_id == user_b for e in group.exceptions):
            raise AppError("exception_exists", 409)
        pair = ExceptionPair(group_id=group.id, user_a_id=user_a, user_b_id=user_b)
        group.exceptions.append(pair)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise AppError("exception_exists", 409) from exc
        return ExceptionEntity(id=str(pair.id), user_a_id=str(user_a), user_b_id=str(user_b))

    async def delete_exception(self, group_id: uuid.UUID, exception_id: uuid.UUID, user: User) -> None:
        group = await self.load(group_id, for_update=True)
        self.require_organizer(group, user.id)
        self.require_open(group)
        pair = next((e for e in group.exceptions if e.id == exception_id), None)
        if pair is None:
            raise AppError("exception_not_found", 404)
        group.exceptions.remove(pair)
        await self.db.commit()

    @staticmethod
    def to_summary(group: Group, viewer_id: uuid.UUID) -> GroupSummaryEntity:
        return GroupSummaryEntity(
            id=str(group.id),
            name=group.name,
            budget=float(group.budget),
            currency=group.currency,
            draw_date=group.draw_date,
            delivery_date=group.delivery_date,
            status=group.status,
            organizer_id=str(group.organizer_id),
            is_organizer=group.organizer_id == viewer_id,
            member_count=len(group.memberships),
        )

    async def to_entity(self, group: Group, viewer_id: uuid.UUID) -> GroupEntity:
        wishlists = await self.wishlists_repository.list_for_group(group.id)
        filled = {w.user_id for w in wishlists if w.is_filled}
        is_organizer = group.organizer_id == viewer_id
        members = [
            MemberEntity(
                id=str(m.user_id),
                name=m.user.display_name if m.user else "?",
                avatar_url=m.user.avatar_url if m.user else None,
                is_organizer=m.user_id == group.organizer_id,
                joined_at=m.joined_at,
                has_wishlist=m.user_id in filled,
            )
            for m in group.memberships
        ]
        exceptions = (
            [ExceptionEntity(id=str(e.id), user_a_id=str(e.user_a_id), user_b_id=str(e.user_b_id)) for e in group.exceptions]
            if is_organizer
            else []
        )
        return GroupEntity(
            **self.to_summary(group, viewer_id).model_dump(),
            drawn_at=group.drawn_at,
            revealed_at=group.revealed_at,
            closed_at=group.closed_at,
            invite_code=group.invite_code,
            invite_url=invite_url(group.invite_code),
            members=members,
            exceptions=exceptions,
        )
