import json
from datetime import date, datetime, timezone

from sqlalchemy import select

from app.domain.models import Assignment, Notification

from .conftest import register


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


async def make_group(gw, organizer, **overrides):
    payload = {"name": "Office New Year", "budget": 15000, "currency": "KZT", "drawDate": today(), "deliveryDate": today()}
    payload.update(overrides)
    response = await gw.post("/api/v1/groups", token=organizer.token, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


async def test_full_exchange(api, db):
    gw = api
    org = await register(gw, "org@example.com", "Aigerim")
    a = await register(gw, "a@example.com", "Dauren")
    b = await register(gw, "b@example.com", "Madina")
    c = await register(gw, "c@example.com", "Timur")
    people = {u.id: u for u in (org, a, b, c)}

    group = await make_group(gw, org)
    gid = group["id"]
    assert group["isOrganizer"] and group["memberCount"] == 1
    assert group["inviteUrl"] == f"http://web.test/?invite={group['inviteCode']}"

    for user in (a, b):
        r = await gw.post("/api/v1/invites/join", token=user.token, json={"code": group["inviteUrl"]})
        assert r.status_code == 200, r.text
    r = await gw.get(f"/api/v1/invites/{group['inviteCode'].lower()}", token=c.token)
    assert r.json()["organizerName"] == "Aigerim" and not r.json()["alreadyMember"]
    assert (await gw.post("/api/v1/invites/join", token=c.token, json={"code": group["inviteCode"]})).status_code == 200
    r = await gw.post("/api/v1/invites/join", token=c.token, json={"code": group["inviteCode"]})
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_member"
    r = await gw.post("/api/v1/invites/join", token=c.token, json={"code": "NOPE1234"})
    assert r.json()["error"]["code"] == "invite_invalid"

    other = await make_group(gw, a, name="Family")
    r = await gw.get("/api/v1/groups", token=a.token)
    assert {g["id"] for g in r.json()} == {gid, other["id"]}

    r = await gw.post(f"/api/v1/groups/{gid}/exceptions", token=b.token, json={"userAId": org.id, "userBId": a.id})
    assert r.json()["error"]["code"] == "organizer_only"
    r = await gw.post(f"/api/v1/groups/{gid}/exceptions", token=org.token, json={"userAId": org.id, "userBId": a.id})
    assert r.status_code == 201
    r = await gw.post(f"/api/v1/groups/{gid}/exceptions", token=org.token, json={"userAId": a.id, "userBId": org.id})
    assert r.json()["error"]["code"] == "exception_exists"
    r = await gw.get(f"/api/v1/groups/{gid}", token=b.token)
    assert r.json()["exceptions"] == []
    assert len(r.json()["members"]) == 4

    for user in people.values():
        r = await gw.post(
            f"/api/v1/groups/{gid}/wishlist/items",
            token=user.token,
            json={"name": f"Book for {user.name}", "comment": "paperback", "link": "https://example.com/book"},
        )
        assert r.status_code == 201, r.text
        r = await gw.put(
            f"/api/v1/groups/{gid}/wishlist", token=user.token, json={"sizes": "M", "doNotGive": "candles"}
        )
        assert r.json()["doNotGive"] == "candles"
    r = await gw.post(
        f"/api/v1/groups/{gid}/wishlist/items", token=b.token, json={"name": "x", "link": "javascript:alert(1)"}
    )
    assert r.status_code == 422
    r = await gw.get(f"/api/v1/groups/{gid}/members/{c.id}/wishlist", token=b.token)
    assert r.json()["error"]["code"] == "wishlist_forbidden"

    r = await gw.post(f"/api/v1/groups/{gid}/draw", token=b.token)
    assert r.json()["error"]["code"] == "organizer_only"
    r = await gw.post(f"/api/v1/groups/{gid}/draw", token=org.token)
    assert r.status_code == 200, r.text
    r = await gw.post(f"/api/v1/groups/{gid}/draw", token=org.token)
    assert r.json()["error"]["code"] == "already_drawn"
    late = await register(gw, "late@example.com", "Late")
    r = await gw.post("/api/v1/invites/join", token=late.token, json={"code": group["inviteCode"]})
    assert r.json()["error"]["code"] == "join_after_draw"

    giving: dict[str, str] = {}
    pair_ids: dict[str, dict[str, str]] = {}
    for user in people.values():
        r = await gw.get(f"/api/v1/groups/{gid}/assignment", token=user.token)
        body = r.json()
        assert body["drawn"] and not body["revealed"]
        assert body["receiving"]["giver"] is None
        giving[user.id] = body["giving"]["recipient"]["id"]
        pair_ids[user.id] = {"giving": body["giving"]["pairId"], "receiving": body["receiving"]["pairId"]}
        givers_of_user = [g for g, r_ in giving.items() if r_ == user.id]
        for giver_id in givers_of_user:
            assert giver_id not in json.dumps(body["receiving"])

    assert sorted(giving) == sorted(people)
    assert sorted(giving.values()) == sorted(people)
    assert all(g != r for g, r in giving.items())
    assert giving[org.id] != a.id and giving[a.id] != org.id

    r = await gw.get(f"/api/v1/groups/{gid}/progress", token=org.token)
    progress = r.json()
    assert progress["total"] == 4 and progress["purchased"] == 0
    assert not any(user_id in json.dumps(progress) for user_id in people)
    r = await gw.get(f"/api/v1/groups/{gid}/reveal", token=org.token)
    assert r.json()["error"]["code"] == "not_revealed"
    r = await gw.get(f"/api/v1/groups/{gid}", token=org.token)
    assert "assignment" not in r.text.lower()

    rows = (await db.scalars(select(Assignment))).all()
    for row in rows:
        stored = f"{row.recipient_token} {row.recipient_lookup}"
        assert not any(user_id in stored for user_id in people)

    recipient_of_b = giving[b.id]
    r = await gw.get(f"/api/v1/groups/{gid}/members/{recipient_of_b}/wishlist", token=b.token)
    assert r.status_code == 200 and r.json()["items"][0]["name"] == f"Book for {people[recipient_of_b].name}"
    not_mine = next(u for u in people if u not in (b.id, recipient_of_b))
    r = await gw.get(f"/api/v1/groups/{gid}/members/{not_mine}/wishlist", token=b.token)
    assert r.status_code == 403

    recipient = people[recipient_of_b]
    pair = pair_ids[b.id]["giving"]
    assert pair_ids[recipient.id]["receiving"] == pair
    r = await gw.post(f"/api/v1/pairs/{pair}/messages", token=b.token, json={"text": "What colour do you like?"})
    assert r.status_code == 201 and r.json()["mine"]
    r = await gw.get(f"/api/v1/pairs/{pair}/messages", token=recipient.token)
    messages = r.json()["items"]
    assert [m["senderRole"] for m in messages] == ["giver"] and messages[0]["mine"] is False
    assert b.id not in r.text
    r = await gw.get(f"/api/v1/pairs/{pair}", token=recipient.token)
    assert r.json()["myRole"] == "recipient" and r.json()["unreadCount"] == 1
    r = await gw.post(f"/api/v1/pairs/{pair}/messages", token=recipient.token, json={"text": "Green!"})
    assert r.status_code == 201
    r = await gw.post(f"/api/v1/pairs/{pair}/read", token=recipient.token)
    assert r.json()["updated"] == 1
    outsider = next(u for u in people.values() if u.id not in (b.id, recipient.id))
    r = await gw.get(f"/api/v1/pairs/{pair}/messages", token=outsider.token)
    assert r.json()["error"]["code"] == "pair_not_found"
    r = await gw.post(f"/api/v1/pairs/{pair}/messages", token=b.token, json={"text": "   "})
    assert r.json()["error"]["code"] == "message_invalid"
    notes = (await db.scalars(select(Notification).where(Notification.kind == "message"))).all()
    assert notes and all(pair not in str(n.params) and b.id not in str(n.params) for n in notes)

    r = await gw.get("/api/v1/notifications", token=recipient.token, params={"lang": "ru"})
    kinds = {n["type"]: n for n in r.json()["items"]}
    assert set(kinds) >= {"draw", "message"}
    assert kinds["draw"]["title"] == "Жеребьёвка проведена"
    assert kinds["message"]["bodyKey"] == "notifMessageFromGiverBody"
    r = await gw.get("/api/v1/notifications", token=recipient.token, lang="kk")
    assert any(n["title"] == "Жеребе өткізілді" for n in r.json()["items"])
    r = await gw.post("/api/v1/notifications/read-all", token=recipient.token)
    assert (await gw.get("/api/v1/notifications/unread-count", token=recipient.token)).json()["unreadCount"] == 0

    r = await gw.put(f"/api/v1/groups/{gid}/assignment/purchased", token=b.token, json={"value": True})
    assert r.json()["giving"]["giftPurchased"] is True
    r = await gw.put(f"/api/v1/groups/{gid}/assignment/received", token=recipient.token, json={"value": True})
    assert r.json()["receiving"]["giftReceived"] is True
    r = await gw.get(f"/api/v1/groups/{gid}/progress", token=org.token)
    assert (r.json()["purchased"], r.json()["received"]) == (1, 1)

    r = await gw.post(f"/api/v1/groups/{gid}/reveal/votes", token=a.token)
    assert r.json()["revealVotes"] == 1 and r.json()["status"] == "drawn"
    r = await gw.post(f"/api/v1/groups/{gid}/reveal/votes", token=c.token)
    assert r.json()["status"] == "revealed"
    r = await gw.get(f"/api/v1/groups/{gid}/reveal", token=org.token)
    pairs = {p["giver"]["id"]: p["recipient"]["id"] for p in r.json()["pairs"]}
    assert pairs == giving
    r = await gw.get(f"/api/v1/groups/{gid}/assignment", token=recipient.token)
    assert r.json()["receiving"]["giver"]["id"] == b.id
    r = await gw.get(f"/api/v1/groups/{gid}", token=org.token)
    assert r.json()["status"] == "revealed"
    r = await gw.get("/api/v1/notifications", token=c.token)
    assert any(n["type"] == "reveal" for n in r.json()["items"])


async def test_reveal_waits_for_gift_day(api):
    gw = api
    org = await register(gw, "o@example.com", "Org")
    others = [await register(gw, f"u{i}@example.com", f"User {i}") for i in range(2)]
    tomorrow = date.fromordinal(datetime.now(timezone.utc).date().toordinal() + 1).isoformat()
    group = await make_group(gw, org, deliveryDate=tomorrow)
    for user in others:
        await gw.post("/api/v1/invites/join", token=user.token, json={"code": group["inviteCode"]})
    assert (await gw.post(f"/api/v1/groups/{group['id']}/draw", token=org.token)).status_code == 200
    for user in (org, *others):
        r = await gw.post(f"/api/v1/groups/{group['id']}/reveal/votes", token=user.token)
    assert r.json()["status"] == "drawn" and r.json()["revealScheduled"] is True
    r = await gw.get(f"/api/v1/groups/{group['id']}/reveal", token=org.token)
    assert r.status_code == 409


async def test_impossible_draw_is_explained(api):
    gw = api
    org = await register(gw, "o@example.com", "Aliya")
    a = await register(gw, "a@example.com", "Bek")
    b = await register(gw, "b@example.com", "Sara")
    group = await make_group(gw, org)
    gid = group["id"]
    for user in (a, b):
        await gw.post("/api/v1/invites/join", token=user.token, json={"code": group["inviteCode"]})
    for other in (a, b):
        await gw.post(f"/api/v1/groups/{gid}/exceptions", token=org.token, json={"userAId": org.id, "userBId": other.id})

    r = await gw.post(f"/api/v1/groups/{gid}/draw", token=org.token, lang="kk")
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "raffle_no_valid_recipient"
    assert error["params"]["name"] == "Aliya" and "Aliya" in error["message"]
    assert "ешкімге сыйлық бере алмайды" in error["message"]

    r = await gw.get(f"/api/v1/groups/{gid}", token=org.token)
    assert r.json()["status"] == "open"

    d = await register(gw, "d@example.com", "Dana")
    await gw.post("/api/v1/invites/join", token=d.token, json={"code": group["inviteCode"]})
    exceptions = r.json()["exceptions"]
    for ex in exceptions:
        await gw.delete(f"/api/v1/groups/{gid}/exceptions/{ex['id']}", token=org.token)
    for x, y in ((org, a), (org, b), (a, b)):
        await gw.post(f"/api/v1/groups/{gid}/exceptions", token=org.token, json={"userAId": x.id, "userBId": y.id})
    r = await gw.post(f"/api/v1/groups/{gid}/draw", token=org.token, lang="ru")
    assert r.json()["error"]["code"] == "raffle_exceptions_conflict"
    assert r.json()["error"]["message"].startswith("С текущими исключениями")

    r = await gw.post(f"/api/v1/groups/{gid}/draw", token=org.token)
    assert r.status_code == 422
    r = await gw.get(f"/api/v1/groups/{gid}", token=org.token)
    assert r.json()["status"] == "open"
