import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.infrastructure.errors import AppError
from app.settings import get_auth_data


def create_access_token(user_id: uuid.UUID, ttl: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {"user_id": str(user_id), "type": "access", "iat": now, "exp": now + ttl}
    auth_data = get_auth_data()
    return jwt.encode(payload, auth_data["secret_key"], algorithm=auth_data["algorithm"])


def decode_access_token(token: str) -> uuid.UUID:
    auth_data = get_auth_data()
    try:
        payload = jwt.decode(
            token, auth_data["secret_key"], algorithms=[auth_data["algorithm"]], options={"require": ["exp"]}
        )
        if payload.get("type") != "access":
            raise AppError("invalid_token", 401)
        return uuid.UUID(payload["user_id"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AppError("invalid_token", 401) from exc


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def new_secret_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)
