import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator

from app.domain.entities.base import ApiModel, required_text

Currency = Literal["KZT", "RUB", "USD", "EUR"]
GroupStatus = Literal["open", "drawing", "drawn", "revealed", "closed"]


def _optional_text(value: str | None) -> str | None:
    return None if value is None else required_text(value)


class GroupCreateEntity(ApiModel):
    name: str = Field(max_length=120)
    budget: Decimal = Field(ge=0, le=1_000_000_000, decimal_places=2)
    currency: Currency = "KZT"
    draw_date: date
    delivery_date: date

    _name = field_validator("name")(required_text)


class GroupUpdateEntity(ApiModel):
    name: str | None = Field(default=None, max_length=120)
    budget: Decimal | None = Field(default=None, ge=0, le=1_000_000_000, decimal_places=2)
    currency: Currency | None = None
    draw_date: date | None = None
    delivery_date: date | None = None

    _name = field_validator("name")(_optional_text)


class MemberEntity(ApiModel):
    id: str
    name: str
    avatar_url: str | None
    is_organizer: bool
    joined_at: datetime
    has_wishlist: bool


class ExceptionEntity(ApiModel):
    id: str
    user_a_id: str
    user_b_id: str


class ExceptionCreateEntity(ApiModel):
    user_a_id: uuid.UUID
    user_b_id: uuid.UUID


class GroupSummaryEntity(ApiModel):
    id: str
    name: str
    budget: float
    currency: Currency
    draw_date: date
    delivery_date: date
    status: GroupStatus
    organizer_id: str
    is_organizer: bool
    member_count: int


class GroupEntity(GroupSummaryEntity):
    drawn_at: datetime | None
    revealed_at: datetime | None
    closed_at: datetime | None
    invite_code: str
    invite_url: str
    members: list[MemberEntity]
    exceptions: list[ExceptionEntity]


class InvitePreviewEntity(ApiModel):
    group_id: str
    name: str
    organizer_name: str | None
    member_count: int
    budget: float
    currency: Currency
    draw_date: date
    delivery_date: date
    status: GroupStatus
    already_member: bool


class JoinEntity(ApiModel):
    code: str = Field(min_length=1, max_length=500)
