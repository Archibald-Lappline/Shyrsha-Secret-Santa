from datetime import datetime, timezone

from .conftest import PASSWORD, register


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


async def make_drawn_group(api, n: int = 3):
    users = [await register(api, f"m{i}@example.com", f"M{i}") for i in range(n)]
    org = users[0]
    r = await api.post(
        "/api/v1/groups",
        token=org.token,
        json={"name": "Family", "budget": 1000, "currency": "KZT", "drawDate": today(), "deliveryDate": "2099-01-01"},
    )
    group = r.json()
    for u in users[1:]:
        assert (await api.post("/api/v1/invites/join", token=u.token, json={"code": group["inviteCode"]})).status_code == 200
    assert (await api.post(f"/api/v1/groups/{group['id']}/draw", token=org.token)).status_code == 200
    return group["id"], users


async def test_first_and_last_name(api):
    r = await api.post(
        "/api/v1/register", json={"email": "n@example.com", "password": PASSWORD, "name": "Aigerim", "lastName": " Sadykova "}
    )
    r = await api.post("/api/v1/register/verify", json={"email": "n@example.com", "code": r.json()["debugCode"]})
    user = r.json()["user"]
    assert (user["firstName"], user["lastName"], user["name"]) == ("Aigerim", "Sadykova", "Aigerim Sadykova")
    token = r.json()["accessToken"]

    r = await api.patch("/api/v1/users/me", token=token, json={"firstName": "Aika", "lastName": "Nur"})
    assert r.json()["name"] == "Aika Nur"
    r = await api.patch("/api/v1/users/me", token=token, json={"lastName": ""})
    assert r.json()["lastName"] is None and r.json()["name"] == "Aika"
    r = await api.patch("/api/v1/users/me", token=token, json={"firstName": "  "})
    assert r.status_code == 422 and r.json()["error"]["code"] == "name_required"
    r = await api.patch("/api/v1/users/me", token=token, json={"avatarUrl": None})
    assert r.json()["avatarUrl"] is None

    await api.patch("/api/v1/users/me", token=token, json={"lastName": "Nur"})
    group = (await api.post(
        "/api/v1/groups", token=token,
        json={"name": "G", "budget": 1, "currency": "KZT", "drawDate": today(), "deliveryDate": today()},
    )).json()
    assert group["members"][0]["name"] == "Aika Nur"


async def test_delete_account(api):
    user = await register(api, "bye@example.com", "Bye")
    r = await api.post("/api/v1/users/me/delete", token=user.token, json={"password": "Wrong12345"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "password_incorrect"
    r = await api.post("/api/v1/users/me/delete", token=user.token, json={})
    assert r.status_code == 403

    await api.post("/api/v1/groups", token=user.token,
                   json={"name": "Solo", "budget": 1, "currency": "KZT", "drawDate": today(), "deliveryDate": today()})
    r = await api.post("/api/v1/users/me/delete", token=user.token, json={"password": PASSWORD})
    assert r.status_code == 204
    assert (await api.get("/api/v1/users/me", token=user.token)).status_code == 401
    r = await api.post("/api/v1/auth/refresh", json={"refreshToken": user.refresh_token})
    assert r.status_code == 401
    await register(api, "bye@example.com", "Again")


async def test_delete_account_is_refused_while_it_would_hurt_others(api):
    org = await register(api, "org@example.com", "Org")
    friend = await register(api, "friend@example.com", "Friend")
    group = (await api.post("/api/v1/groups", token=org.token,
                            json={"name": "Open one", "budget": 1, "currency": "KZT", "drawDate": "2099-01-01",
                                  "deliveryDate": "2099-01-02"})).json()
    await api.post("/api/v1/invites/join", token=friend.token, json={"code": group["inviteCode"]})

    r = await api.post("/api/v1/users/me/delete", token=org.token, json={"password": PASSWORD}, lang="ru")
    assert r.status_code == 409 and r.json()["error"]["code"] == "account_organizes_groups"
    assert "Open one" in r.json()["error"]["message"]

    assert (await api.post("/api/v1/users/me/delete", token=friend.token, json={"password": PASSWORD})).status_code == 204
    r = await api.get(f"/api/v1/groups/{group['id']}", token=org.token)
    assert r.json()["memberCount"] == 1


async def test_delete_account_during_and_after_an_exchange(api):
    gid, (org, a, b) = await make_drawn_group(api)
    r = await api.post("/api/v1/users/me/delete", token=a.token, json={"password": PASSWORD})
    assert r.status_code == 409 and r.json()["error"]["code"] == "account_in_active_exchange"

    await api.post(f"/api/v1/groups/{gid}/reveal", token=org.token)
    await api.post(f"/api/v1/groups/{gid}/close", token=org.token)
    assert (await api.post("/api/v1/users/me/delete", token=org.token, json={"password": PASSWORD})).status_code == 204
    r = await api.get(f"/api/v1/groups/{gid}", token=a.token)
    assert r.status_code == 200 and r.json()["organizerId"] == a.id and r.json()["isOrganizer"]


async def test_organizer_reveals_and_closes(api):
    org = await register(api, "o@example.com", "O")
    group = (await api.post("/api/v1/groups", token=org.token,
                            json={"name": "Early", "budget": 1, "currency": "KZT", "drawDate": today(),
                                  "deliveryDate": today()})).json()
    r = await api.post(f"/api/v1/groups/{group['id']}/reveal", token=org.token)
    assert r.status_code == 409 and r.json()["error"]["code"] == "reveal_needs_draw"

    gid, (org, a, b) = await make_drawn_group(api)
    r = await api.post(f"/api/v1/groups/{gid}/reveal", token=a.token)
    assert r.status_code == 403 and r.json()["error"]["code"] == "organizer_only"
    r = await api.post(f"/api/v1/groups/{gid}/close", token=org.token)
    assert r.status_code == 409 and r.json()["error"]["code"] == "close_needs_reveal"

    r = await api.post(f"/api/v1/groups/{gid}/reveal", token=org.token)
    assert r.status_code == 200 and r.json()["status"] == "revealed"
    assert len((await api.get(f"/api/v1/groups/{gid}/reveal", token=b.token)).json()["pairs"]) == 3
    notes = (await api.get("/api/v1/notifications", token=b.token)).json()["items"]
    assert any(n["type"] == "reveal" for n in notes)
    r = await api.post(f"/api/v1/groups/{gid}/reveal", token=org.token)
    assert r.json()["error"]["code"] == "already_revealed"

    pair = (await api.get(f"/api/v1/groups/{gid}/assignment", token=a.token)).json()["giving"]["pairId"]
    r = await api.post(f"/api/v1/groups/{gid}/close", token=org.token)
    assert r.status_code == 200 and r.json()["status"] == "closed"
    notes = (await api.get("/api/v1/notifications", token=a.token, lang="ru")).json()["items"]
    assert any(n["type"] == "closed" and n["title"] == "Группа закрыта" for n in notes)

    g = (await api.get(f"/api/v1/groups/{gid}", token=a.token)).json()
    assert g["status"] == "closed" and g["closedAt"]
    mine = (await api.get(f"/api/v1/groups/{gid}/assignment", token=a.token)).json()
    assert mine["revealed"] and mine["receiving"]["giver"] is not None
    assert (await api.get(f"/api/v1/groups/{gid}/reveal", token=a.token)).status_code == 200
    assert (await api.get(f"/api/v1/pairs/{pair}/messages", token=a.token)).status_code == 200
    for method, path, body in [
        ("post", f"/api/v1/groups/{gid}/wishlist/items", {"name": "x"}),
        ("put", f"/api/v1/groups/{gid}/wishlist", {"sizes": "M", "doNotGive": ""}),
        ("put", f"/api/v1/groups/{gid}/assignment/purchased", {"value": True}),
        ("post", f"/api/v1/pairs/{pair}/messages", {"text": "hi"}),
    ]:
        r = await getattr(api, method)(path, token=a.token, json=body)
        assert r.status_code == 409 and r.json()["error"]["code"] == "group_closed", (path, r.text)
    assert (await api.post(f"/api/v1/groups/{gid}/close", token=org.token)).status_code == 200
