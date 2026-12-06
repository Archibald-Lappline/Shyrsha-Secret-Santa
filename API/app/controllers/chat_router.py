import asyncio
import contextlib
import uuid
from datetime import datetime

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.database.session import async_session_maker
from app.domain.entities.chat import ChatInfoEntity, MessageCreateEntity, MessageEntity, MessagePageEntity, ReadResultEntity
from app.infrastructure.chat_hub import chat_hub
from app.infrastructure.chat_service import ChatService
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.errors import AppError
from app.infrastructure.i18n import pick_language, translate
from app.infrastructure.security import decode_access_token
from app.settings import settings

router = APIRouter()
ws_router = APIRouter()


@router.get("/{pair_id}", response_model=ChatInfoEntity, summary="My side of a pair's chat and the unread count")
async def chat_info(pair_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ChatInfoEntity:
    service = ChatService(db)
    return await service.info(await service.context(pair_id, user.id))


@router.get("/{pair_id}/messages", response_model=MessagePageEntity, summary="Chat history, oldest first")
async def list_messages(
    pair_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
    before: datetime | None = Query(default=None, description="Load messages older than this timestamp"),
    limit: int = Query(default=50, ge=1, le=100),
) -> MessagePageEntity:
    service = ChatService(db)
    return await service.messages(await service.context(pair_id, user.id), before, limit)


@router.post("/{pair_id}/messages", status_code=201, response_model=MessageEntity, summary="Send a message")
async def send_message(pair_id: uuid.UUID, data: MessageCreateEntity, user: CurrentUser, db: DbSession) -> MessageEntity:
    service = ChatService(db)
    return await service.send(await service.context(pair_id, user.id), data.text)


@router.post("/{pair_id}/read", response_model=ReadResultEntity, summary="Mark the other side's messages read")
async def read_messages(pair_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ReadResultEntity:
    service = ChatService(db)
    return ReadResultEntity(updated=await service.mark_read(await service.context(pair_id, user.id)))


@ws_router.websocket("/ws/pairs/{pair_id}")
async def chat_socket(websocket: WebSocket, pair_id: uuid.UUID) -> None:
    language = pick_language(websocket.headers.get("accept-language"))
    await websocket.accept()

    try:
        first = await asyncio.wait_for(websocket.receive_json(), timeout=settings.WS_AUTH_TIMEOUT_SECONDS)
        if not isinstance(first, dict) or first.get("type") != "auth":
            raise ValueError("expected auth frame")
        user_id = decode_access_token(str(first.get("token", "")))
        async with async_session_maker() as db:
            ctx = await ChatService(db).context(pair_id, user_id)
    except (asyncio.TimeoutError, ValueError, AppError, WebSocketDisconnect):
        with contextlib.suppress(Exception):
            await websocket.close(code=4401)
        return

    room = str(pair_id)
    chat_hub.connect(room, websocket, ctx.role)
    try:
        await websocket.send_json({"type": "ready", "pairId": room, "myRole": ctx.role})
        while True:
            try:
                frame = await websocket.receive_json()
            except ValueError:
                continue
            kind = frame.get("type") if isinstance(frame, dict) else None
            if kind == "ping":
                await websocket.send_json({"type": "pong"})
                continue
            if kind not in ("message", "read"):
                continue
            async with async_session_maker() as db:
                service = ChatService(db)
                try:
                    if kind == "message":
                        await service.send(ctx, str(frame.get("text", "")))
                    else:
                        await service.mark_read(ctx)
                except AppError as exc:
                    await websocket.send_json(
                        {"type": "error", "code": exc.code, "message": translate(exc.code, language, exc.params)}
                    )
    except WebSocketDisconnect:
        pass
    finally:
        chat_hub.disconnect(room, websocket, ctx.role)
