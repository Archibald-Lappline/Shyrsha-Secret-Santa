from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.domain.entities.base import ApiModel, Language, clean_text


class UserEntity(ApiModel):
    id: str
    name: str
    first_name: str
    last_name: str | None
    avatar_url: str | None
    language: Language
    auth_provider: Literal["email", "telegram"]
    contact: str
    created_at: datetime


class UserUpdateEntity(ApiModel):
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    avatar_url: str | None = Field(default=None, max_length=1024)
    language: Language | None = None

    _names = field_validator("first_name", "last_name")(clean_text)


class AccountDeleteEntity(ApiModel):
    password: str | None = Field(default=None, max_length=128)
