import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.groups_repository import GroupsRepository
from app.application.messages_repository import MessagesRepository
from app.domain.entities.chat import ChatInfoEntity, MessageEntity, MessagePageEntity, PairContext
from app.domain.models import Message
from app.domain.models.base import utcnow
from app.infrastructure.chat_hub import chat_hub
from app.infrastructure.draw_service import DrawService
from app.infrastructure.errors import AppError
from app.infrastructure.notifications_service import NotificationsService
from app.settings import settings


class ChatService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.messages_repository = MessagesRepository(db)

    async def context(self, pair_id: uuid.UUID, user_id: uuid.UUID) -> PairContext:
        return await DrawService(self.db).pair_context(pair_id, user_id)

    async def info(self, ctx: PairContext) -> ChatInfoEntity:
        return ChatInfoEntity(
            pair_id=str(ctx.pair_id),
            group_id=str(ctx.group_id),
            my_role=ctx.role,
            revealed=ctx.revealed,
            unread_count=await self.messages_repository.unread_count(ctx.pair_id, ctx.role),
        )

    async def messages(self, ctx: PairContext, before: datetime | None, limit: int) -> MessagePageEntity:
        rows, has_more = await self.messages_repository.page(ctx.pair_id, before, limit)
        return MessagePageEntity(items=[self.to_entity(m, ctx.role) for m in rows], has_more=has_more)

    async def send(self, ctx: PairContext, text: str) -> MessageEntity:
        if ctx.closed:
            raise AppError("group_closed", 409)
        limit = settings.MAX_MESSAGE_LENGTH
        text = text.strip()
        if not text or len(text) > limit:
            raise AppError("message_invalid", 422, {"max": limit})

        message = Message(pair_id=ctx.pair_id, sender_role=ctx.role, text=text, created_at=utcnow())
        self.messages_repository.add(message)
        await self.db.commit()

        entity = self.to_entity(message, ctx.role)
        await chat_hub.publish(
            {"type": "message", "pairId": str(ctx.pair_id), "message": entity.model_dump(by_alias=True, mode="json")}
        )
        group = await GroupsRepository(self.db).get(ctx.group_id)
        if group is not None:
            await NotificationsService(self.db).notify_message(group, ctx.counterpart_user_id, ctx.role)
        return entity

    async def mark_read(self, ctx: PairContext) -> int:
        updated = await self.messages_repository.mark_read(ctx.pair_id, ctx.role, utcnow())
        await self.db.commit()
        if updated:
            await chat_hub.publish({"type": "read", "pairId": str(ctx.pair_id), "readerRole": ctx.role})
        return updated

    @staticmethod
    def to_entity(message: Message, my_role: str) -> MessageEntity:
        return MessageEntity(
            id=str(message.id),
            pair_id=str(message.pair_id),
            sender_role=message.sender_role,
            mine=message.sender_role == my_role,
            text=message.text,
            created_at=message.created_at,
            read_at=message.read_at,
        )
