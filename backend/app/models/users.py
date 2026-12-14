from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import UserRole
from app.locale import FALLBACK_LOCALE
from app.models.base import Base, IdPrimaryKey, Timestamps, string_enum

if TYPE_CHECKING:
    from app.models.listings import Listing


class User(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    email_verified_at: Mapped[datetime | None]
    phone: Mapped[str | None] = mapped_column(String(20), unique=True)
    phone_verified_at: Mapped[datetime | None]
    password_hash: Mapped[str] = mapped_column(String(255))
    avatar_path: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        string_enum(UserRole), default=UserRole.USER, server_default=UserRole.USER.value
    )
    locale: Mapped[str] = mapped_column(String(2), default=FALLBACK_LOCALE, server_default=FALLBACK_LOCALE)

    listings: Mapped[list[Listing]] = relationship(back_populates="author", lazy="raise")


class AccessToken(IdPrimaryKey, Base):
    """Токен входа: фронт передаёт его в заголовке Authorization: Bearer, в базе лежит только хэш."""

    __tablename__ = "access_tokens"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    user: Mapped[User] = relationship(lazy="raise")
