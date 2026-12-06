from datetime import datetime
from typing import Any

from pydantic import Field

from app.domain.entities.base import ApiModel


class NotificationEntity(ApiModel):
    id: str
    type: str
    group_id: str | None
    group_name: str | None
    days_left: int | None
    title_key: str
    body_key: str
    title: str
    body: str
    params: dict[str, Any]
    read: bool
    created_at: datetime


class NotificationPageEntity(ApiModel):
    items: list[NotificationEntity]
    unread_count: int


class UnreadCountEntity(ApiModel):
    unread_count: int


class PushKeysEntity(ApiModel):
    p256dh: str = Field(max_length=255)
    auth: str = Field(max_length=255)


class PushSubscriptionEntity(ApiModel):
    endpoint: str = Field(max_length=2048, pattern=r"^https://")
    keys: PushKeysEntity


class PushUnsubscribeEntity(ApiModel):
    endpoint: str = Field(max_length=2048)


class PushConfigEntity(ApiModel):
    enabled: bool
    vapid_public_key: str | None
