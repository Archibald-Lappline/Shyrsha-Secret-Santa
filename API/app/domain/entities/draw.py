from datetime import date, datetime
from typing import Literal

from app.domain.entities.base import ApiModel, UserProfileEntity
from app.domain.entities.group import GroupStatus


class DrawResultEntity(ApiModel):
    group_id: str
    status: Literal["drawn"]
    drawn_at: datetime
    participant_count: int


class GivingSideEntity(ApiModel):
    pair_id: str
    recipient: UserProfileEntity
    gift_purchased: bool
    gift_received: bool


class ReceivingSideEntity(ApiModel):
    pair_id: str
    gift_purchased: bool
    gift_received: bool
    giver: UserProfileEntity | None


class AssignmentEntity(ApiModel):
    group_id: str
    drawn: bool
    revealed: bool
    giving: GivingSideEntity | None
    receiving: ReceivingSideEntity | None


class StatusUpdateEntity(ApiModel):
    value: bool = True


class ProgressEntity(ApiModel):
    group_id: str
    status: GroupStatus
    total: int
    purchased: int
    received: int
    reveal_votes: int
    reveal_votes_needed: int
    has_voted: bool
    reveal_scheduled: bool
    delivery_date: date


class RevealedPairEntity(ApiModel):
    giver: UserProfileEntity
    recipient: UserProfileEntity
    gift_purchased: bool
    gift_received: bool


class RevealEntity(ApiModel):
    group_id: str
    revealed_at: datetime
    pairs: list[RevealedPairEntity]
