import uuid
from pathlib import Path

from app.infrastructure.errors import AppError
from app.settings import settings

_SIGNATURES: list[tuple[bytes, str]] = [
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpg"),
    (b"GIF87a", "gif"),
    (b"GIF89a", "gif"),
]


def detect_image_type(data: bytes) -> str | None:
    for signature, ext in _SIGNATURES:
        if data.startswith(signature):
            return ext
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def save_avatar(data: bytes) -> str:
    max_mb = round(settings.AVATAR_MAX_BYTES / (1024 * 1024), 1)
    ext = detect_image_type(data)
    if not data or len(data) > settings.AVATAR_MAX_BYTES or ext is None:
        raise AppError("avatar_invalid", 422, {"max_mb": max_mb})
    folder = Path(settings.MEDIA_ROOT) / "avatars"
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{ext}"
    (folder / filename).write_bytes(data)
    return f"{settings.MEDIA_URL.rstrip('/')}/avatars/{filename}"


def validate_avatar_url(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    value = value.strip()
    own_prefix = settings.MEDIA_URL.rstrip("/") + "/"
    if value.startswith(("https://", "http://")) or value.startswith(own_prefix):
        return value
    raise AppError("url_invalid", 422)


def delete_avatar_file(url: str | None) -> None:
    prefix = settings.MEDIA_URL.rstrip("/") + "/avatars/"
    if not url or not url.startswith(prefix):
        return
    name = url[len(prefix) :]
    if "/" in name or "\\" in name or name.startswith("."):
        return
    (Path(settings.MEDIA_ROOT) / "avatars" / name).unlink(missing_ok=True)
