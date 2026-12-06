import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import Field

from app.domain.entities.base import ApiModel

ChatRole = Literal["giver", "recipient"]


class MessageEntity(ApiModel):
    id: str
    pair_id: str
    sender_role: ChatRole
    mine: bool
    text: str
    created_at: datetime
    read_at: datetime | None


class MessagePageEntity(ApiModel):
    items: list[MessageEntity]
    has_more: bool


class MessageCreateEntity(ApiModel):
    text: str = Field(max_length=4000)


class ChatInfoEntity(ApiModel):
    pair_id: str
    group_id: str
    my_role: ChatRole
    revealed: bool
    unread_count: int


class ReadResultEntity(ApiModel):
    updated: int


@dataclass(frozen=True)
class PairContext:
    pair_id: uuid.UUID
    group_id: uuid.UUID
    group_name: str
    role: str
    counterpart_user_id: uuid.UUID
    revealed: bool
    closed: bool = False
