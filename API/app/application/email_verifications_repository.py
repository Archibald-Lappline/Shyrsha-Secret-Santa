import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import EmailVerification


class EmailVerificationsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_for_user(self, user_id: uuid.UUID) -> EmailVerification | None:
        return await self.db.scalar(select(EmailVerification).where(EmailVerification.user_id == user_id))

    def add(self, verification: EmailVerification) -> None:
        self.db.add(verification)

    async def delete_for_user(self, user_id: uuid.UUID) -> None:
        await self.db.execute(delete(EmailVerification).where(EmailVerification.user_id == user_id))
