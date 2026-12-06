from datetime import datetime, timedelta, timezone

from app.database.session import async_session_maker
from app.infrastructure.draw_service import DrawService
from app.infrastructure.notifications_service import NotificationsService

from .conftest import register


async def tick() -> None:
    async with async_session_maker() as session:
        await DrawService(session).scheduler_tick()


def day(offset: int = 0) -> str:
    return (datetime.now(timezone.utc).date() + timedelta(days=offset)).isoformat()


async def test_scheduler_draws_on_draw_date(api):
    gw = api
    org = await register(gw, "o@example.com", "Org")
    members = [await register(gw, f"m{i}@example.com", f"M{i}") for i in range(3)]
    r = await gw.post(
        "/api/v1/groups",
        token=org.token,
        json={"name": "Auto", "budget": 5000, "currency": "KZT", "drawDate": day(), "deliveryDate": day(5)},
    )
    group = r.json()
    for user in members:
        await gw.post("/api/v1/invites/join", token=user.token, json={"code": group["inviteCode"]})

    future = (
        await gw.post(
            "/api/v1/groups",
            token=org.token,
            json={"name": "Later", "budget": 1, "currency": "USD", "drawDate": day(2), "deliveryDate": day(3)},
        )
    ).json()

    await tick()

    assert (await gw.get(f"/api/v1/groups/{group['id']}", token=org.token)).json()["status"] == "drawn"
    assert (await gw.get(f"/api/v1/groups/{future['id']}", token=org.token)).json()["status"] == "open"
    r = await gw.get(f"/api/v1/groups/{group['id']}/assignment", token=members[0].token)
    assert r.json()["giving"] is not None
    r = await gw.get("/api/v1/notifications", token=members[1].token)
    assert [n["type"] for n in r.json()["items"]] == ["draw"]


async def test_scheduler_reports_failure_to_organizer_once(api):
    gw = api
    org = await register(gw, "o@example.com", "Org")
    r = await gw.post(
        "/api/v1/groups",
        token=org.token,
        json={"name": "Lonely", "budget": 0, "currency": "KZT", "drawDate": day(), "deliveryDate": day(1)},
    )
    gid = r.json()["id"]

    await tick()
    await tick()

    assert (await gw.get(f"/api/v1/groups/{gid}", token=org.token)).json()["status"] == "open"
    r = await gw.get("/api/v1/notifications", token=org.token)
    failures = [n for n in r.json()["items"] if n["type"] == "draw_failed"]
    assert len(failures) == 1
    assert "at least 2 participants" in failures[0]["body"]


async def test_delivery_reminders(api):
    gw = api
    org = await register(gw, "o@example.com", "Org")
    guest = await register(gw, "g@example.com", "Guest")
    group = (
        await gw.post(
            "/api/v1/groups",
            token=org.token,
            json={"name": "Soon", "budget": 100, "currency": "EUR", "drawDate": day(), "deliveryDate": day(1)},
        )
    ).json()
    await gw.post("/api/v1/invites/join", token=guest.token, json={"code": group["inviteCode"]})
    await gw.post(f"/api/v1/groups/{group['id']}/draw", token=org.token)

    for _ in range(2):
        async with async_session_maker() as session:
            await NotificationsService(session).send_delivery_reminders()

    r = await gw.get("/api/v1/notifications", token=guest.token, lang="ru")
    reminders = [n for n in r.json()["items"] if n["type"] == "delivery"]
    assert len(reminders) == 1
    assert reminders[0]["daysLeft"] == 1
    assert reminders[0]["body"] == "До вручения подарков в «Soon» осталось дн.: 1."
