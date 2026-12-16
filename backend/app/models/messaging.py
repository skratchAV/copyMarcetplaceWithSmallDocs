"""Переписка покупателя с автором объявления."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, IdPrimaryKey, Timestamps
from app.models.listings import Listing
from app.models.users import User


class Conversation(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("listing_id", "buyer_id"),)

    listing_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("listings.id", ondelete="CASCADE"))
    buyer_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    seller_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))

    listing: Mapped[Listing] = relationship(lazy="raise")
    buyer: Mapped[User] = relationship(foreign_keys=[buyer_id], lazy="raise")
    seller: Mapped[User] = relationship(foreign_keys=[seller_id], lazy="raise")
    messages: Mapped[list[Message]] = relationship(order_by="(Message.created_at, Message.id)", lazy="raise")

    def has_participant(self, user_id: int) -> bool:
        return user_id in (self.buyer_id, self.seller_id)


class Message(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "messages"
    __table_args__ = (Index(None, "conversation_id", "created_at"),)

    conversation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("conversations.id", ondelete="CASCADE"))
    sender_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    body: Mapped[str] = mapped_column(Text)
    read_at: Mapped[datetime | None]
