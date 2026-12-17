"""Регистрация и вход. Войти можно по email или по номеру телефона — как на 999.md."""

from typing import Any, Literal

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import exists, or_, select

from app import presenters
from app.auth import BCRYPT_MAX_PASSWORD_BYTES, CurrentToken, CurrentUser, hash_password, issue_token, password_matches
from app.database import DbSession
from app.errors import ErrorBag, InvalidInput
from app.messaging.conversations import unread_count_for
from app.models import User
from app.rate_limit import limit_auth_attempts
from app.request_input import read_json_object

MOLDOVAN_PHONE_PATTERN = r"^\+373\d{8}$"
"""Молдавский номер в международном формате: +373 и 8 цифр."""

router = APIRouter()


class Registration(BaseModel):
    name: str = Field(max_length=100)
    email: EmailStr = Field(max_length=255)
    phone: str = Field(pattern=MOLDOVAN_PHONE_PATTERN)
    password: str = Field(min_length=8)
    password_confirmation: str | None = None
    locale: Literal["ro", "ru"] | None = None
    device_name: str | None = Field(None, max_length=100)


class Credentials(BaseModel):
    login: str = Field(max_length=255)
    password: str
    device_name: str | None = Field(None, max_length=100)


@router.post("/auth/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(limit_auth_attempts)])
async def register(request: Request, session: DbSession) -> dict[str, Any]:
    data = await read_json_object(request)
    bag = ErrorBag()
    registration = bag.parse(Registration, data)
    await _check_contacts_are_free(session, bag, data)
    if registration is not None:
        _check_password(bag, registration)
    bag.raise_if_any()

    user = User(
        name=registration.name,
        email=registration.email,
        phone=registration.phone,
        password_hash=hash_password(registration.password),
    )
    if registration.locale is not None:
        user.locale = registration.locale
    session.add(user)
    await session.flush()
    token = await issue_token(session, user, registration.device_name)
    await session.commit()
    await session.refresh(user)
    return {"token": token, "user": presenters.current_user(user)}


@router.post("/auth/login", dependencies=[Depends(limit_auth_attempts)])
async def login(request: Request, session: DbSession) -> dict[str, Any]:
    bag = ErrorBag()
    credentials = bag.parse(Credentials, await read_json_object(request))
    bag.raise_if_any()

    user = await session.scalar(
        select(User).where(or_(User.email == credentials.login, User.phone == credentials.login)).limit(1)
    )
    if user is None or not password_matches(credentials.password, user.password_hash):
        raise InvalidInput({"login": ["These credentials do not match our records."]})
    token = await issue_token(session, user, credentials.device_name)
    await session.commit()
    return {"token": token, "user": presenters.current_user(user)}


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(session: DbSession, token: CurrentToken) -> Response:
    await session.delete(token)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me")
async def me(session: DbSession, user: CurrentUser) -> dict[str, Any]:
    return {"data": await _profile_with_unread_count(session, user)}


@router.patch("/me")
async def update_profile(request: Request, session: DbSession, user: CurrentUser) -> dict[str, Any]:
    """Меняются только переданные поля. Email и телефон — логины, поэтому их смена требует текущий пароль."""
    data = await read_json_object(request)
    bag = ErrorBag()
    update = bag.parse(ProfileUpdate, data)
    for field in PROFILE_FIELDS:
        if field in data and data[field] is None:
            bag.add(field, f"The {field} field is required.")
    bag.raise_if_any()

    changes = {
        field: value
        for field, value in update.model_dump(exclude_unset=True, exclude={"current_password"}).items()
        if value != getattr(user, field)
    }
    await _check_contacts_are_free(session, bag, changes, except_user_id=user.id)
    if changes.keys() & {"email", "phone"} and not password_matches(update.current_password or "", user.password_hash):
        bag.add("current_password", "The password is incorrect.")
    bag.raise_if_any()

    for field, value in changes.items():
        setattr(user, field, value)
    await session.commit()
    await session.refresh(user)
    return {"data": await _profile_with_unread_count(session, user)}


class ProfileUpdate(BaseModel):
    name: str = Field(None, min_length=1, max_length=100)
    email: EmailStr = Field(None, max_length=255)
    phone: str = Field(None, pattern=MOLDOVAN_PHONE_PATTERN)
    locale: Literal["ro", "ru"] = None
    current_password: str | None = None


PROFILE_FIELDS = ("name", "email", "phone", "locale")
"""Пустая строка во входных данных становится null; для этих полей это попытка стереть обязательное значение."""


async def _profile_with_unread_count(session: DbSession, user: User) -> dict[str, Any]:
    unread_messages_count = await unread_count_for(session, user.id)
    return {**presenters.current_user(user), "unread_messages_count": unread_messages_count}


async def _check_contacts_are_free(
    session: DbSession, bag: ErrorBag, data: dict[str, Any], except_user_id: int | None = None
) -> None:
    for field, column in (("email", User.email), ("phone", User.phone)):
        value = data.get(field)
        if not isinstance(value, str):
            continue
        taken = exists().where(column == value)
        if except_user_id is not None:
            taken = taken.where(User.id != except_user_id)
        if await session.scalar(select(taken)):
            bag.add(field, f"The {field} has already been taken.")


def _check_password(bag: ErrorBag, registration: Registration) -> None:
    if len(registration.password.encode()) > BCRYPT_MAX_PASSWORD_BYTES:
        bag.add("password", f"The password field must not be greater than {BCRYPT_MAX_PASSWORD_BYTES} bytes.")
    if registration.password != registration.password_confirmation:
        bag.add("password", "The password field confirmation does not match.")
