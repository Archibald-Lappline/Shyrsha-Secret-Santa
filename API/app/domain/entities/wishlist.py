from datetime import datetime
from urllib.parse import urlparse

from pydantic import Field, field_validator

from app.domain.entities.base import ApiModel, required_text


def _safe_link(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("link must be an http(s) URL")
    return value


def _optional_text(value: str | None) -> str | None:
    return None if value is None else required_text(value)


class WishlistItemEntity(ApiModel):
    id: str
    name: str
    comment: str
    link: str


class WishlistEntity(ApiModel):
    user_id: str
    group_id: str
    items: list[WishlistItemEntity]
    sizes: str
    do_not_give: str
    updated_at: datetime | None


class WishlistPrefsEntity(ApiModel):
    sizes: str = Field(default="", max_length=500)
    do_not_give: str = Field(default="", max_length=2000)


class WishlistItemCreateEntity(ApiModel):
    name: str = Field(max_length=200)
    comment: str = Field(default="", max_length=1000)
    link: str = Field(default="", max_length=2048)

    _name = field_validator("name")(required_text)
    _link = field_validator("link")(_safe_link)


class WishlistItemUpdateEntity(ApiModel):
    name: str | None = Field(default=None, max_length=200)
    comment: str | None = Field(default=None, max_length=1000)
    link: str | None = Field(default=None, max_length=2048)

    _name = field_validator("name")(_optional_text)
    _link = field_validator("link")(_safe_link)
