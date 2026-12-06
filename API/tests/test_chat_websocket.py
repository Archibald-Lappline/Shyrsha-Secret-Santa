import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.infrastructure.security import create_access_token
from app.main import app

from .conftest import PASSWORD


def register(client: TestClient, email: str, name: str) -> dict:
    r = client.post("/api/v1/register", json={"email": email, "password": PASSWORD, "name": name})
    assert r.status_code == 202, r.text
    r = client.post("/api/v1/register/verify", json={"email": email, "code": r.json()["debugCode"]})
    assert r.status_code == 200, r.text
    return {"id": r.json()["user"]["id"], "token": r.json()["accessToken"]}


def auth(user: dict) -> dict:
    return {"Authorization": f"Bearer {user['token']}"}


async def test_websocket_chat(api):
    today = datetime.now(timezone.utc).date().isoformat()
    with TestClient(app) as client:
        users = [register(client, f"u{i}@example.com", f"U{i}") for i in range(3)]
        group = client.post(
            "/api/v1/groups",
            headers=auth(users[0]),
            json={"name": "Chat", "budget": 1000, "currency": "KZT", "drawDate": today, "deliveryDate": today},
        ).json()
        for user in users[1:]:
            assert client.post("/api/v1/invites/join", headers=auth(user), json={"code": group["inviteCode"]}).status_code == 200
        assert client.post(f"/api/v1/groups/{group['id']}/draw", headers=auth(users[0])).status_code == 200

        giver = users[0]
        mine = client.get(f"/api/v1/groups/{group['id']}/assignment", headers=auth(giver)).json()
        pair = mine["giving"]["pairId"]
        recipient = next(
            u
            for u in users
            if client.get(f"/api/v1/groups/{group['id']}/assignment", headers=auth(u)).json()["receiving"]["pairId"] == pair
        )

        with client.websocket_connect(f"/ws/pairs/{pair}") as r_ws, client.websocket_connect(f"/ws/pairs/{pair}") as g_ws:
            r_ws.send_json({"type": "auth", "token": recipient["token"]})
            assert r_ws.receive_json() == {"type": "ready", "pairId": pair, "myRole": "recipient"}
            g_ws.send_json({"type": "auth", "token": giver["token"]})
            assert g_ws.receive_json()["myRole"] == "giver"

            g_ws.send_json({"type": "message", "text": "Hi! Any allergies?"})
            assert g_ws.receive_json()["message"]["mine"] is True
            received = r_ws.receive_json()
            assert received["message"]["mine"] is False and received["message"]["senderRole"] == "giver"
            assert giver["id"] not in str(received)

            r_ws.send_json({"type": "read"})
            assert g_ws.receive_json() == {"type": "read", "pairId": pair, "readerRole": "recipient"}

            g_ws.send_json({"type": "message", "text": ""})
            assert g_ws.receive_json()["code"] == "message_invalid"

        with client.websocket_connect(f"/ws/pairs/{pair}") as stranger:
            stranger.send_json({"type": "auth", "token": create_access_token(uuid.uuid4(), timedelta(minutes=5))})
            with pytest.raises(WebSocketDisconnect) as closed:
                stranger.receive_json()
            assert closed.value.code == 4401

        history = client.get(f"/api/v1/pairs/{pair}/messages", headers=auth(recipient)).json()
        assert [m["text"] for m in history["items"]] == ["Hi! Any allergies?"]
