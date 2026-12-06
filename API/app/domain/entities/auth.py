from typing import Literal

from pydantic import EmailStr, Field, field_validator

from app.domain.entities.base import ApiModel, Language, clean_text, required_text
from app.domain.entities.user import UserEntity


class RegisterEntity(ApiModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    name: str = Field(max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    avatar_url: str | None = Field(default=None, max_length=1024)
    language: Language | None = None

    _name = field_validator("name")(required_text)
    _last_name = field_validator("last_name")(clean_text)


class VerifyEmailEntity(ApiModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")


class ResendCodeEntity(ApiModel):
    email: EmailStr


class VerificationSentEntity(ApiModel):
    email: str
    expires_in: int
    resend_in: int
    debug_code: str | None = None


class LoginEntity(ApiModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshEntity(ApiModel):
    refresh_token: str = Field(min_length=10, max_length=200)


class TokenEntity(ApiModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserEntity
    is_new_user: bool = False


class TelegramConfigEntity(ApiModel):
    enabled: bool
    bot_username: str | None


class TelegramStartRequest(ApiModel):
    language: Language | None = None


class TelegramStartEntity(ApiModel):
    token: str
    code: str
    bot_url: str
    expires_in: int


class TelegramStatusEntity(ApiModel):
    status: Literal["pending", "confirmed", "cancelled", "expired"]
    auth: TokenEntity | None = None
