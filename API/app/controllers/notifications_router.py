import uuid

from fastapi import APIRouter, Query, Request, Response

from app.domain.entities.notification import NotificationPageEntity, UnreadCountEntity
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.errors import request_language
from app.infrastructure.i18n import SUPPORTED_LANGUAGES
from app.infrastructure.notifications_service import NotificationsService

router = APIRouter()


@router.get("", response_model=NotificationPageEntity, summary="My notifications, newest first")
async def list_notifications(
    user: CurrentUser,
    request: Request,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    unread_only: bool = Query(default=False, alias="unreadOnly"),
    lang: str | None = Query(default=None, description="en | ru | kk; defaults to Accept-Language"),
) -> NotificationPageEntity:
    language = lang if lang in SUPPORTED_LANGUAGES else request_language(request)
    return await NotificationsService(db).list(user, language, unread_only=unread_only, offset=offset, limit=limit)


@router.get("/unread-count", response_model=UnreadCountEntity, summary="Unread notifications")
async def unread_count(user: CurrentUser, db: DbSession) -> UnreadCountEntity:
    return UnreadCountEntity(unread_count=await NotificationsService(db).unread_count(user))


@router.post("/read-all", status_code=204, summary="Mark all read")
async def read_all(user: CurrentUser, db: DbSession) -> Response:
    await NotificationsService(db).read_all(user)
    return Response(status_code=204)


@router.post("/{notification_id}/read", status_code=204, summary="Mark one read")
async def read_one(notification_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    await NotificationsService(db).read_one(notification_id, user)
    return Response(status_code=204)
