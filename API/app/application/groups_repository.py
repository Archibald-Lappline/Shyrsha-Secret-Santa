import uuid
from datetime import date

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import ExceptionPair, Group, Membership


class GroupsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, group_id: uuid.UUID, *, for_update: bool = False) -> Group | None:
        stmt = select(Group).where(Group.id == group_id).execution_options(populate_existing=True)
        if for_update:
            stmt = stmt.with_for_update()
        return await self.db.scalar(stmt)

    async def get_by_invite_code(self, code: str, *, for_update: bool = False) -> Group | None:
        stmt = select(Group).where(Group.invite_code == code).execution_options(populate_existing=True)
        if for_update:
            stmt = stmt.with_for_update()
        return await self.db.scalar(stmt)

    async def invite_code_exists(self, code: str) -> bool:
        return await self.db.scalar(select(Group.id).where(Group.invite_code == code)) is not None

    async def list_for_user(self, user_id: uuid.UUID) -> list[Group]:
        groups = await self.db.scalars(
            select(Group)
            .join(Membership, Membership.group_id == Group.id)
            .where(Membership.user_id == user_id)
            .order_by(Group.created_at.desc())
        )
        return list(groups)

    async def due_for_draw(self, today: date) -> list[uuid.UUID]:
        ids = await self.db.scalars(select(Group.id).where(Group.status == "open", Group.draw_date <= today))
        return list(ids)

    async def waiting_for_reveal(self, today: date) -> list[uuid.UUID]:
        ids = await self.db.scalars(select(Group.id).where(Group.status == "drawn", Group.delivery_date <= today))
        return list(ids)

    async def upcoming_deliveries(self, start: date, end: date) -> list[Group]:
        groups = await self.db.scalars(
            select(Group).where(
                Group.status.in_(("drawn", "revealed")),
                Group.delivery_date >= start,
                Group.delivery_date <= end,
            )
        )
        return list(groups)

    def add(self, group: Group) -> None:
        self.db.add(group)

    async def delete(self, group: Group) -> None:
        await self.db.delete(group)

    async def delete_member_exceptions(self, group_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self.db.execute(
            delete(ExceptionPair).where(
                ExceptionPair.group_id == group_id,
                or_(ExceptionPair.user_a_id == user_id, ExceptionPair.user_b_id == user_id),
            )
        )
