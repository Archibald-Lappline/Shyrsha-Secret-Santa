from fastapi import APIRouter, Request

from app.domain.entities.auth import (
    RegisterEntity,
    ResendCodeEntity,
    TokenEntity,
    VerificationSentEntity,
    VerifyEmailEntity,
)
from app.infrastructure.auth_service import AuthService
from app.infrastructure.dependencies import DbSession
from app.infrastructure.errors import request_language

router = APIRouter()


@router.post(
    "",
    status_code=202,
    response_model=VerificationSentEntity,
    summary="User registration",
    description="Creates an unconfirmed account (password: 8+ characters, letters and digits) and emails a 6-digit code. "
    "Nothing is signed in until the code is sent to `/register/verify`.",
)
async def register_user(data: RegisterEntity, request: Request, db: DbSession) -> VerificationSentEntity:
    return await AuthService(db).register(data, request_language(request))


@router.post(
    "/verify",
    response_model=TokenEntity,
    summary="Confirm the email with the code and sign in",
    description="After 5 wrong codes a new one must be requested. Codes are valid for 10 minutes.",
)
async def verify_email(data: VerifyEmailEntity, db: DbSession) -> TokenEntity:
    return await AuthService(db).verify_email(data)


@router.post(
    "/resend",
    response_model=VerificationSentEntity,
    summary="Email a new confirmation code",
    description="At most once a minute per account.",
)
async def resend_code(data: ResendCodeEntity, db: DbSession) -> VerificationSentEntity:
    return await AuthService(db).resend_code(data.email)
