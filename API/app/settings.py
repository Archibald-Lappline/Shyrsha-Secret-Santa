from datetime import date, datetime
from pathlib import Path
from typing import Literal
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str | None = None
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "postgres"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str | None = None

    SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_TTL_MINUTES: int = 15
    REFRESH_TOKEN_TTL_DAYS: int = 30
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_LOCK_MINUTES: int = 5

    PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    PUBLIC_WEB_URL: str = "http://localhost:3000"
    APP_TIMEZONE: str = "Asia/Almaty"

    MEDIA_ROOT: str = "media"
    MEDIA_URL: str = "/media"
    AVATAR_MAX_BYTES: int = 2 * 1024 * 1024

    ASSIGNMENT_ENC_KEY: str
    ASSIGNMENT_HMAC_KEY: str = Field(min_length=32)

    TELEGRAM_BOT_TOKEN: str | None = None
    TELEGRAM_BOT_USERNAME: str | None = None
    TELEGRAM_POLLING: bool = True
    TELEGRAM_LOGIN_TTL_SECONDS: int = 300

    EMAIL_BACKEND: Literal["console", "smtp"] = "console"
    EMAIL_DEBUG_CODES: bool = False
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_SECURITY: Literal["starttls", "ssl", "none"] = "starttls"
    EMAIL_CODE_TTL_MINUTES: int = 10
    EMAIL_CODE_MAX_ATTEMPTS: int = 5
    EMAIL_CODE_RESEND_SECONDS: int = 60

    VAPID_PUBLIC_KEY: str | None = None
    VAPID_PRIVATE_KEY: str | None = None
    VAPID_SUBJECT: str = "mailto:admin@shyrsha.local"

    SCHEDULER_ENABLED: bool = True
    SCHEDULER_INTERVAL_SECONDS: int = 60
    REMINDER_INTERVAL_SECONDS: int = 3600
    REMINDER_DAYS_BEFORE: int = 3
    MESSAGE_PUSH_COOLDOWN_SECONDS: int = 300

    MAX_MEMBERS_PER_GROUP: int = 100
    MAX_WISHLIST_ITEMS: int = 30
    MAX_MESSAGE_LENGTH: int = 2000
    WS_AUTH_TIMEOUT_SECONDS: float = 10.0

    @model_validator(mode="after")
    def _build_database_url(self) -> "Settings":
        if not self.DATABASE_URL:
            if not self.POSTGRES_PASSWORD:
                raise ValueError("Set DATABASE_URL or POSTGRES_PASSWORD in .env")
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{quote_plus(self.POSTGRES_USER)}:{quote_plus(self.POSTGRES_PASSWORD)}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        if self.EMAIL_BACKEND == "smtp":
            self.SMTP_FROM = self.SMTP_FROM or self.SMTP_USERNAME
            if not (self.SMTP_HOST and self.SMTP_FROM):
                raise ValueError("EMAIL_BACKEND=smtp needs SMTP_HOST and SMTP_USERNAME (or SMTP_FROM)")
            self.SMTP_PASSWORD = self.SMTP_PASSWORD.replace(" ", "")
            self.EMAIL_DEBUG_CODES = False
        if not Path(self.MEDIA_ROOT).is_absolute():
            self.MEDIA_ROOT = str(BASE_DIR / self.MEDIA_ROOT)
        return self

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.APP_TIMEZONE)

    def today(self) -> date:
        return datetime.now(self.tz).date()

    @property
    def push_enabled(self) -> bool:
        return bool(self.VAPID_PUBLIC_KEY and self.VAPID_PRIVATE_KEY)


settings = Settings()


def get_auth_data() -> dict[str, str]:
    return {"secret_key": settings.SECRET_KEY, "algorithm": settings.ALGORITHM}
