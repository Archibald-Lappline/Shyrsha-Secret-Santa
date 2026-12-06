import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet

_TMP = Path(tempfile.mkdtemp(prefix="shyrsha-tests-"))
os.environ.update(
    {
        "DATABASE_URL": f"sqlite+aiosqlite:///{(_TMP / 'test.db').as_posix()}",
        "SECRET_KEY": "test-secret-key-that-is-long-enough-0123456789",
        "ASSIGNMENT_ENC_KEY": Fernet.generate_key().decode(),
        "ASSIGNMENT_HMAC_KEY": "h" * 48,
        "PUBLIC_WEB_URL": "http://web.test",
        "MEDIA_ROOT": str(_TMP / "media"),
        "SCHEDULER_ENABLED": "false",
        "TELEGRAM_BOT_TOKEN": "",
        "TELEGRAM_POLLING": "false",
        "VAPID_PUBLIC_KEY": "",
        "VAPID_PRIVATE_KEY": "",
        "APP_TIMEZONE": "UTC",
        "EMAIL_BACKEND": "console",
        "EMAIL_DEBUG_CODES": "true",
    }
)

import httpx  # noqa: E402
import pytest  # noqa: E402

from app.database.session import async_session_maker, engine  # noqa: E402
from app.domain.models import Base  # noqa: E402
from app.main import app  # noqa: E402


class Api:
    def __init__(self) -> None:
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://api.test")

    async def request(self, method: str, path: str, token: str | None = None, lang: str | None = None, **kw: Any):
        headers = kw.pop("headers", {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if lang:
            headers["Accept-Language"] = lang
        return await self.client.request(method, path, headers=headers, **kw)

    async def get(self, path: str, **kw: Any) -> httpx.Response:
        return await self.request("GET", path, **kw)

    async def post(self, path: str, **kw: Any) -> httpx.Response:
        return await self.request("POST", path, **kw)

    async def put(self, path: str, **kw: Any) -> httpx.Response:
        return await self.request("PUT", path, **kw)

    async def patch(self, path: str, **kw: Any) -> httpx.Response:
        return await self.request("PATCH", path, **kw)

    async def delete(self, path: str, **kw: Any) -> httpx.Response:
        return await self.request("DELETE", path, **kw)


@dataclass
class TestUser:
    id: str
    name: str
    email: str
    token: str
    refresh_token: str


PASSWORD = "Winter2026"


async def register(api: Api, email: str, name: str, password: str = PASSWORD) -> TestUser:
    r = await api.post("/api/v1/register", json={"email": email, "password": password, "name": name})
    assert r.status_code == 202, r.text
    r = await api.post("/api/v1/register/verify", json={"email": email, "code": r.json()["debugCode"]})
    assert r.status_code == 200, r.text
    body = r.json()
    return TestUser(
        id=body["user"]["id"], name=name, email=email, token=body["accessToken"], refresh_token=body["refreshToken"]
    )


@pytest.fixture
async def api():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    client = Api()
    yield client
    await client.client.aclose()


@pytest.fixture
async def db():
    async with async_session_maker() as session:
        yield session
