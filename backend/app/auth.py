"""Вход по токену: фронт хранит токен и передаёт его в заголовке Authorization: Bearer."""

import hashlib
import secrets
from typing import Annotated

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.database import DbSession
from app.models import AccessToken, User

DEFAULT_DEVICE_NAME = "web"
BCRYPT_MAX_PASSWORD_BYTES = 72

_bearer = HTTPBearer(auto_error=False)
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def password_matches(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def _hash_token(plain_token: str) -> str:
    return hashlib.sha256(plain_token.encode()).hexdigest()


async def issue_token(session: AsyncSession, user: User, device_name: str | None) -> str:
    plain_token = secrets.token_urlsafe(40)
    session.add(AccessToken(user_id=user.id, name=device_name or DEFAULT_DEVICE_NAME, token_hash=_hash_token(plain_token)))
    return plain_token


async def _find_token(session: AsyncSession, credentials: HTTPAuthorizationCredentials | None) -> AccessToken | None:
    if credentials is None:
        return None
    return await session.scalar(
        select(AccessToken)
        .where(AccessToken.token_hash == _hash_token(credentials.credentials))
        .options(joinedload(AccessToken.user))
    )


async def current_token(session: DbSession, credentials: BearerCredentials) -> AccessToken:
    token = await _find_token(session, credentials)
    if token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unauthenticated.")
    return token


async def current_user(token: Annotated[AccessToken, Depends(current_token)]) -> User:
    return token.user


async def current_user_if_any(session: DbSession, credentials: BearerCredentials) -> User | None:
    """Для страниц, открытых всем: гость с неверным токеном — просто гость, а не ошибка 401."""
    token = await _find_token(session, credentials)
    return token.user if token else None


CurrentToken = Annotated[AccessToken, Depends(current_token)]
CurrentUser = Annotated[User, Depends(current_user)]
OptionalUser = Annotated[User | None, Depends(current_user_if_any)]
