from fastapi import APIRouter, Response

from app.domain.entities.notification import PushConfigEntity, PushSubscriptionEntity, PushUnsubscribeEntity
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.notifications_service import NotificationsService

router = APIRouter()


@router.get("/config", response_model=PushConfigEntity, summary="Is Web Push available, and the VAPID public key")
async def push_config() -> PushConfigEntity:
    return NotificationsService.push_config()


@router.post("/subscriptions", status_code=201, response_model=PushConfigEntity, summary="Save this browser's push subscription")
async def subscribe(data: PushSubscriptionEntity, user: CurrentUser, db: DbSession) -> PushConfigEntity:
    return await NotificationsService(db).subscribe(data, user)


@router.post("/unsubscribe", status_code=204, summary="Forget a push subscription")
async def unsubscribe(data: PushUnsubscribeEntity, user: CurrentUser, db: DbSession) -> Response:
    await NotificationsService(db).unsubscribe(data.endpoint, user)
    return Response(status_code=204)
