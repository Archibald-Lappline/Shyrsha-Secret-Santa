import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Assignment, AutoDrawFailure, Draw, RevealVote


class DrawsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, group_id: uuid.UUID) -> Draw | None:
        return await self.db.get(Draw, group_id)

    def add(self, obj: Draw | Assignment) -> None:
        self.db.add(obj)

    async def get_assignment(self, pair_id: uuid.UUID) -> Assignment | None:
        return await self.db.get(Assignment, pair_id)

    async def assignment_by_giver(self, group_id: uuid.UUID, giver_id: uuid.UUID) -> Assignment | None:
        return await self.db.scalar(
            select(Assignment).where(Assignment.group_id == group_id, Assignment.giver_id == giver_id)
        )

    async def assignment_by_lookup(self, group_id: uuid.UUID, lookup: str) -> Assignment | None:
        return await self.db.scalar(
            select(Assignment).where(Assignment.group_id == group_id, Assignment.recipient_lookup == lookup)
        )

    async def assignments(self, group_id: uuid.UUID) -> list[Assignment]:
        return list(await self.db.scalars(select(Assignment).where(Assignment.group_id == group_id)))

    async def get_vote(self, group_id: uuid.UUID, user_id: uuid.UUID) -> RevealVote | None:
        return await self.db.get(RevealVote, (group_id, user_id))

    def add_vote(self, vote: RevealVote) -> None:
        self.db.add(vote)

    async def count_votes(self, group_id: uuid.UUID) -> int:
        count = await self.db.scalar(select(func.count()).select_from(RevealVote).where(RevealVote.group_id == group_id))
        return count or 0

    async def voters(self, group_id: uuid.UUID) -> set[uuid.UUID]:
        return set(await self.db.scalars(select(RevealVote.user_id).where(RevealVote.group_id == group_id)))

    async def delete_vote(self, group_id: uuid.UUID, user_id: uuid.UUID) -> None:
        await self.db.execute(delete(RevealVote).where(RevealVote.group_id == group_id, RevealVote.user_id == user_id))

    async def get_failure(self, group_id: uuid.UUID) -> AutoDrawFailure | None:
        return await self.db.get(AutoDrawFailure, group_id)

    def add_failure(self, failure: AutoDrawFailure) -> None:
        self.db.add(failure)

    async def delete_failure(self, group_id: uuid.UUID) -> None:
        await self.db.execute(delete(AutoDrawFailure).where(AutoDrawFailure.group_id == group_id))
