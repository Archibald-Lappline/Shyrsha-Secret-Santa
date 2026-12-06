from fastapi import APIRouter, Request, Response

from app.domain.entities.auth import (
    LoginEntity,
    RefreshEntity,
    TelegramConfigEntity,
    TelegramStartEntity,
    TelegramStartRequest,
    TelegramStatusEntity,
    TokenEntity,
)
from app.infrastructure.auth_service import AuthService
from app.infrastructure.dependencies import DbSession
from app.infrastructure.errors import request_language
from app.infrastructure.telegram_auth_service import TelegramAuthService

router = APIRouter()


@router.post(
    "/login",
    response_model=TokenEntity,
    summary="Sign in with email and password",
    description="Returns an access token (15 min) and a refresh token. After 5 wrong passwords the account is locked for 5 minutes.",
)
async def login(data: LoginEntity, db: DbSession) -> TokenEntity:
    return await AuthService(db).login(data)


@router.post("/refresh", response_model=TokenEntity, summary="Exchange a refresh token for new tokens")
async def refresh(data: RefreshEntity, db: DbSession) -> TokenEntity:
    return await AuthService(db).refresh(data.refresh_token)


@router.post("/logout", status_code=204, summary="Revoke a refresh token")
async def logout(data: RefreshEntity, db: DbSession) -> Response:
    await AuthService(db).logout(data.refresh_token)
    return Response(status_code=204)


@router.get("/telegram/config", response_model=TelegramConfigEntity, summary="Is Telegram sign-in available")
async def telegram_config(db: DbSession) -> TelegramConfigEntity:
    return await TelegramAuthService(db).config()


@router.post(
    "/telegram/start",
    response_model=TelegramStartEntity,
    summary="Start signing in with Telegram",
    description="Returns a link to the bot (`botUrl`) and a code to compare with the one the bot shows. "
    "Open the link, then poll `/auth/telegram/status/{token}`.",
)
async def telegram_start(data: TelegramStartRequest, request: Request, db: DbSession) -> TelegramStartEntity:
    return await TelegramAuthService(db).start(data.language or request_language(request))


@router.get(
    "/telegram/status/{token}",
    response_model=TelegramStatusEntity,
    summary="Poll a Telegram sign-in",
    description="`pending` until the person confirms in the bot; then `confirmed` with the tokens, once.",
)
async def telegram_status(token: str, db: DbSession) -> TelegramStatusEntity:
    return await TelegramAuthService(db).status(token)
