from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.users_repository import UsersRepository
from app.database.session import get_db
from app.domain.models import User
from app.infrastructure.errors import AppError
from app.infrastructure.security import decode_access_token

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Security(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("not_authenticated", 401)
    user_id = decode_access_token(credentials.credentials)
    user = await UsersRepository(db).get_by_id(user_id)
    if user is None:
        raise AppError("invalid_token", 401)
    return user


DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
