from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from sqlalchemy import text

from app.infrastructure.telegram_auth_service import TelegramAuthService
from app.infrastructure.telegram_bot import set_bot

from .conftest import PASSWORD, register

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082"
)


async def test_register_and_login(api):
    user = await register(api, "New@Example.com", " Asel ")
    r = await api.get("/api/v1/users/me", token=user.token)
    assert r.json()["name"] == "Asel" and r.json()["contact"] == "new@example.com"
    assert r.json()["authProvider"] == "email"

    r = await api.post("/api/v1/auth/login", json={"email": "NEW@example.com", "password": PASSWORD})
    assert r.status_code == 200, r.text
    assert r.json()["user"]["id"] == user.id and not r.json()["isNewUser"]

    r = await api.post("/api/v1/auth/login", json={"email": "new@example.com", "password": "wrong-pass1"}, lang="ru")
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_credentials"
    assert r.json()["error"]["message"] != "invalid_credentials"
    r = await api.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    assert r.status_code == 401 and r.json()["error"]["code"] == "invalid_credentials"


async def sign_up(api, email: str, name: str = "Asel", password: str = PASSWORD) -> dict:
    r = await api.post("/api/v1/register", json={"email": email, "password": password, "name": name})
    assert r.status_code == 202, r.text
    return r.json()


async def test_registration_needs_the_emailed_code(api, db):
    body = await sign_up(api, "Code@Example.com")
    assert "accessToken" not in body and body["email"] == "code@example.com"
    assert body["expiresIn"] == 600 and body["resendIn"] == 60 and len(body["debugCode"]) == 6
    code = body["debugCode"]

    r = await api.post("/api/v1/auth/login", json={"email": "code@example.com", "password": PASSWORD}, lang="ru")
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_not_verified"
    assert r.json()["error"]["message"] == "Сначала подтвердите почту: введите код из письма."
    r = await api.post("/api/v1/auth/login", json={"email": "code@example.com", "password": "Wrong12345"})
    assert r.json()["error"]["code"] == "invalid_credentials"

    wrong = "000000" if code != "000000" else "111111"
    r = await api.post("/api/v1/register/verify", json={"email": "code@example.com", "code": wrong}, lang="ru")
    assert r.status_code == 400 and r.json()["error"]["params"] == {"attemptsLeft": 4}
    assert r.json()["error"]["message"] == "Неверный код. Осталось попыток: 4."

    r = await api.post("/api/v1/register/verify", json={"email": "CODE@example.com", "code": code})
    assert r.status_code == 200 and r.json()["isNewUser"] and r.json()["user"]["name"] == "Asel"
    r = await api.post("/api/v1/register/verify", json={"email": "code@example.com", "code": code})
    assert r.json()["error"]["code"] == "email_code_expired"

    r = await api.post("/api/v1/auth/login", json={"email": "code@example.com", "password": PASSWORD})
    assert r.status_code == 200
    rows = (await db.execute(text("select code_hash from email_verifications"))).scalars().all()
    assert rows == []


async def test_wrong_codes_burn_the_code(api):
    code = (await sign_up(api, "x@example.com"))["debugCode"]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(4):
        r = await api.post("/api/v1/register/verify", json={"email": "x@example.com", "code": wrong})
        assert r.json()["error"]["code"] == "email_code_invalid"
    r = await api.post("/api/v1/register/verify", json={"email": "x@example.com", "code": wrong})
    assert r.status_code == 429 and r.json()["error"]["code"] == "email_code_attempts"
    r = await api.post("/api/v1/register/verify", json={"email": "x@example.com", "code": code})
    assert r.json()["error"]["code"] == "email_code_attempts"
    r = await api.post("/api/v1/register/verify", json={"email": "x@example.com", "code": "12ab56"})
    assert r.status_code == 422


async def test_resend_has_a_cooldown_and_replaces_the_code(api, db):
    first = (await sign_up(api, "re@example.com"))["debugCode"]
    r = await api.post("/api/v1/register/resend", json={"email": "re@example.com"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "email_code_cooldown"
    assert 0 < r.json()["error"]["params"]["seconds"] <= 60

    await db.execute(text("update email_verifications set sent_at = :t"), {"t": datetime.now(timezone.utc) - timedelta(minutes=2)})
    await db.commit()
    r = await api.post("/api/v1/register/resend", json={"email": "re@example.com"})
    assert r.status_code == 200
    second = r.json()["debugCode"]
    if second != first:
        r = await api.post("/api/v1/register/verify", json={"email": "re@example.com", "code": first})
        assert r.json()["error"]["code"] == "email_code_invalid"
    assert (await api.post("/api/v1/register/verify", json={"email": "re@example.com", "code": second})).status_code == 200

    for email in ("nobody@example.com", "re@example.com"):
        r = await api.post("/api/v1/register/resend", json={"email": email})
        assert r.status_code == 200 and r.json()["debugCode"] is None


async def test_expired_code(api, db):
    code = (await sign_up(api, "old@example.com"))["debugCode"]
    await db.execute(text("update email_verifications set expires_at = :t"), {"t": datetime.now(timezone.utc) - timedelta(seconds=1)})
    await db.commit()
    r = await api.post("/api/v1/register/verify", json={"email": "old@example.com", "code": code})
    assert r.json()["error"]["code"] == "email_code_expired"


async def test_unconfirmed_signup_can_be_redone(api):
    await sign_up(api, "owner@example.com", name="Squatter", password="Squat12345")
    body = await sign_up(api, "owner@example.com", name="Owner")
    assert body["debugCode"] is None and body["resendIn"] > 0
    r = await api.post("/api/v1/auth/login", json={"email": "owner@example.com", "password": "Squat12345"})
    assert r.json()["error"]["code"] == "invalid_credentials"


async def test_register_rejects_weak_password_and_duplicates(api):
    r = await api.post("/api/v1/register", json={"email": "w@example.com", "password": "short", "name": "W"})
    assert r.status_code == 422
    r = await api.post("/api/v1/register", json={"email": "w@example.com", "password": "onlyletters", "name": "W"})
    assert r.json()["error"]["code"] == "password_weak"
    await register(api, "w@example.com", "W")
    r = await api.post("/api/v1/register", json={"email": "W@example.com", "password": PASSWORD, "name": "W2"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"


async def test_wrong_passwords_lock_the_account(api):
    await register(api, "lock@example.com", "L")
    for _ in range(5):
        r = await api.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": "Wrong12345"})
        assert r.json()["error"]["code"] == "invalid_credentials"
    r = await api.post("/api/v1/auth/login", json={"email": "lock@example.com", "password": PASSWORD})
    assert r.status_code == 429 and r.json()["error"]["code"] == "login_locked"
    assert r.json()["error"]["params"]["seconds"] > 0


async def test_refresh_rotation_reuse_and_logout(api):
    user = await register(api, "r@example.com", "R")
    r = await api.post("/api/v1/auth/refresh", json={"refreshToken": user.refresh_token})
    assert r.status_code == 200
    new_refresh = r.json()["refreshToken"]
    r = await api.post("/api/v1/auth/refresh", json={"refreshToken": user.refresh_token})
    assert r.status_code == 401
    r = await api.post("/api/v1/auth/refresh", json={"refreshToken": new_refresh})
    assert r.status_code == 401

    r = await api.post("/api/v1/auth/login", json={"email": "r@example.com", "password": PASSWORD})
    refresh = r.json()["refreshToken"]
    assert (await api.post("/api/v1/auth/logout", json={"refreshToken": refresh})).status_code == 204
    r = await api.post("/api/v1/auth/refresh", json={"refreshToken": refresh})
    assert r.status_code == 401


async def test_profile_and_avatar(api):
    user = await register(api, "p@example.com", "P")
    r = await api.patch("/api/v1/users/me", token=user.token, json={"firstName": "Perizat", "language": "kk"})
    assert r.json()["name"] == "Perizat" and r.json()["language"] == "kk"
    r = await api.patch("/api/v1/users/me", token=user.token, json={"avatarUrl": "data:image/png;base64,AAA"})
    assert r.json()["error"]["code"] == "url_invalid"
    r = await api.post("/api/v1/users/me/avatar", token=user.token, files={"file": ("a.png", PNG_1PX, "image/png")})
    assert r.status_code == 200 and r.json()["avatarUrl"].endswith(".png")
    r = await api.post(
        "/api/v1/users/me/avatar", token=user.token, files={"file": ("a.png", b"<svg onload=alert(1)>", "image/png")}
    )
    assert r.json()["error"]["code"] == "avatar_invalid"
    r = await api.get("/api/v1/users/me")
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


class FakeBot:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def username(self) -> str:
        return "shyrsha_test_bot"

    async def send_message(self, chat_id: int, text: str, **extra: Any) -> None:
        self.sent.append({"chat_id": chat_id, "text": text, **extra})

    async def call(self, method: str, **params: Any) -> Any:
        self.calls.append((method, params))
        return True

    async def profile_photo(self, user_id: int, max_bytes: int) -> bytes | None:
        return PNG_1PX

    async def aclose(self) -> None:
        return None


@pytest.fixture
def bot():
    fake = FakeBot()
    set_bot(fake)  # type: ignore[arg-type]
    yield fake
    set_bot(None)


SENDER = {"id": 777, "first_name": "Nurlan", "username": "nurlan", "language_code": "ru"}


async def bot_update(db, update: dict[str, Any]) -> None:
    await TelegramAuthService(db).handle_update(update)


def start_message(token: str, chat_id: int = 777) -> dict[str, Any]:
    return {"message": {"chat": {"id": chat_id, "type": "private"}, "from": SENDER, "text": f"/start {token}"}}


def press(button: dict[str, Any], chat_id: int = 777) -> dict[str, Any]:
    return {
        "callback_query": {
            "id": "cb1",
            "from": SENDER,
            "data": button["callback_data"],
            "message": {"message_id": 5, "chat": {"id": chat_id}},
        }
    }


async def test_telegram_disabled_without_token(api):
    r = await api.get("/api/v1/auth/telegram/config")
    assert r.json() == {"enabled": False, "botUsername": None}
    r = await api.post("/api/v1/auth/telegram/start", json={})
    assert r.status_code == 503 and r.json()["error"]["code"] == "telegram_not_configured"


async def test_telegram_bot_login(api, db, bot):
    r = await api.get("/api/v1/auth/telegram/config")
    assert r.json() == {"enabled": True, "botUsername": "shyrsha_test_bot"}

    r = await api.post("/api/v1/auth/telegram/start", json={"language": "kk"})
    start = r.json()
    token = start["token"]
    assert start["botUrl"] == f"https://t.me/shyrsha_test_bot?start={token}" and len(start["code"]) == 4
    assert (await api.get(f"/api/v1/auth/telegram/status/{token}")).json()["status"] == "pending"

    await bot_update(db, start_message(token))
    confirm = bot.sent[-1]
    assert start["code"] in confirm["text"] and "Shyrsha-ға кіресіз бе?" in confirm["text"]
    ok_button, cancel_button = confirm["reply_markup"]["inline_keyboard"][0]
    assert (await api.get(f"/api/v1/auth/telegram/status/{token}")).json()["status"] == "pending"

    await bot_update(db, press(ok_button, chat_id=999))
    assert (await api.get(f"/api/v1/auth/telegram/status/{token}")).json()["status"] == "pending"

    await bot_update(db, press(ok_button))
    r = await api.get(f"/api/v1/auth/telegram/status/{token}")
    body = r.json()
    assert body["status"] == "confirmed" and body["auth"]["isNewUser"]
    user = body["auth"]["user"]
    assert user["name"] == "Nurlan" and user["authProvider"] == "telegram" and user["contact"] == "@nurlan"
    assert user["language"] == "kk" and user["avatarUrl"].endswith(".png")
    assert (await api.get(f"/api/v1/auth/telegram/status/{token}")).json() == {"status": "expired", "auth": None}

    me = await api.get("/api/v1/users/me", token=body["auth"]["accessToken"])
    assert me.json()["id"] == user["id"]

    token2 = (await api.post("/api/v1/auth/telegram/start", json={})).json()["token"]
    await bot_update(db, start_message(token2))
    await bot_update(db, press(bot.sent[-1]["reply_markup"]["inline_keyboard"][0][0]))
    again = (await api.get(f"/api/v1/auth/telegram/status/{token2}")).json()
    assert again["auth"]["user"]["id"] == user["id"] and not again["auth"]["isNewUser"]

    r = await api.post("/api/v1/auth/login", json={"email": "x@example.com", "password": PASSWORD})
    assert r.json()["error"]["code"] == "invalid_credentials"


async def test_telegram_cancel_and_unknown_links(api, db, bot):
    token = (await api.post("/api/v1/auth/telegram/start", json={})).json()["token"]
    await bot_update(db, start_message(token))
    cancel_button = bot.sent[-1]["reply_markup"]["inline_keyboard"][0][1]
    await bot_update(db, press(cancel_button))
    assert (await api.get(f"/api/v1/auth/telegram/status/{token}")).json()["status"] == "cancelled"

    await bot_update(db, start_message("not-a-real-token"))
    assert "устарела" in bot.sent[-1]["text"]
    await bot_update(db, {"message": {"chat": {"id": 777, "type": "private"}, "from": SENDER, "text": "/start"}})
    assert "Привет" in bot.sent[-1]["text"]


async def test_smtp_backend_emails_the_code(api, monkeypatch):
    from app.infrastructure import mailer
    from app.settings import settings

    sent = []
    monkeypatch.setattr(settings, "EMAIL_BACKEND", "smtp")
    monkeypatch.setattr(settings, "SMTP_FROM", "Shyrsha <no-reply@example.com>")
    monkeypatch.setattr(mailer, "_send_smtp", lambda message: sent.append(message))

    r = await api.post("/api/v1/register", json={"email": "m@example.com", "password": PASSWORD, "name": "M"}, lang="ru")
    assert r.status_code == 202 and r.json()["debugCode"] is None
    message = sent[0]
    assert message["To"] == "m@example.com" and message["Subject"] == "Код подтверждения Shyrsha"
    code = next(word.rstrip(".") for word in message.get_content().split() if word.rstrip(".").isdigit() and len(word.rstrip(".")) == 6)
    assert (await api.post("/api/v1/register/verify", json={"email": "m@example.com", "code": code})).status_code == 200

    def broken(message):
        raise OSError("connection refused")

    monkeypatch.setattr(mailer, "_send_smtp", broken)
    r = await api.post("/api/v1/register", json={"email": "f@example.com", "password": PASSWORD, "name": "F"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "email_send_failed"
    monkeypatch.setattr(mailer, "_send_smtp", lambda message: sent.append(message))
    assert (await api.post("/api/v1/register/resend", json={"email": "f@example.com"})).status_code == 200
