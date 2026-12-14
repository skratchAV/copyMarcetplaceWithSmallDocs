from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    ColumnElement,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    and_,
    func,
    or_,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import settings
from app.enums import Currency, ListingStatus, OfferType, PriceType
from app.models.base import Base, IdPrimaryKey, Timestamps, string_enum
from app.models.catalog import Category, ListingAttribute, ListingAttributeOption, Location
from app.models.users import User


class Listing(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "listings"
    __table_args__ = (
        Index(None, "status", "category_id", "published_at"),
        Index(None, "status", "location_id"),
    )

    PUBLICATION_DAYS = 30

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    category_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("categories.id", ondelete="RESTRICT"))
    location_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("locations.id", ondelete="RESTRICT"))
    offer_type: Mapped[OfferType] = mapped_column(string_enum(OfferType))
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    price: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[Currency | None] = mapped_column(string_enum(Currency, length=3))
    price_type: Mapped[PriceType] = mapped_column(string_enum(PriceType))
    status: Mapped[ListingStatus] = mapped_column(
        string_enum(ListingStatus), default=ListingStatus.DRAFT, server_default=ListingStatus.DRAFT.value
    )
    published_at: Mapped[datetime | None]
    expires_at: Mapped[datetime | None]
    views_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    deleted_at: Mapped[datetime | None]

    author: Mapped[User] = relationship(back_populates="listings", lazy="raise")
    category: Mapped[Category] = relationship(lazy="raise")
    location: Mapped[Location] = relationship(lazy="raise")
    attribute_values: Mapped[list[ListingAttributeValue]] = relationship(
        order_by="ListingAttributeValue.id", lazy="raise"
    )
    images: Mapped[list[ListingImage]] = relationship(
        order_by="(ListingImage.position, ListingImage.id)", lazy="raise"
    )

    @classmethod
    def not_deleted(cls) -> ColumnElement[bool]:
        return cls.deleted_at.is_(None)

    @classmethod
    def visible_in_catalog(cls) -> ColumnElement[bool]:
        return and_(
            cls.not_deleted(),
            cls.status == ListingStatus.ACTIVE,
            or_(cls.expires_at.is_(None), cls.expires_at > func.now()),
        )

    def is_visible_in_catalog(self, now: datetime) -> bool:
        return (
            self.deleted_at is None
            and self.status == ListingStatus.ACTIVE
            and (self.expires_at is None or self.expires_at > now)
        )

    @property
    def cover_image(self) -> ListingImage | None:
        return self.images[0] if self.images else None


class ListingAttributeValue(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "listing_attribute_values"
    __table_args__ = (
        UniqueConstraint("listing_id", "listing_attribute_id"),
        Index(None, "listing_attribute_id", "listing_attribute_option_id"),
        Index(None, "listing_attribute_id", "value_number"),
    )

    MAX_NUMBER = Decimal("9999999999999")
    """Предел колонки value_number — numeric(15, 2)."""

    listing_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("listings.id", ondelete="CASCADE"))
    listing_attribute_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("listing_attributes.id", ondelete="CASCADE")
    )
    listing_attribute_option_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("listing_attribute_options.id", ondelete="CASCADE")
    )
    value_number: Mapped[Decimal | None] = mapped_column(Numeric(15, 2))
    value_text: Mapped[str | None] = mapped_column(String(255))
    value_boolean: Mapped[bool | None] = mapped_column(Boolean)

    listing_attribute: Mapped[ListingAttribute] = relationship(lazy="raise")
    option: Mapped[ListingAttributeOption | None] = relationship(lazy="raise")


class ListingImage(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "listing_images"
    __table_args__ = (Index(None, "listing_id", "position"),)

    listing_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("listings.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    @property
    def url(self) -> str:
        return f"{settings.public_storage_url}/{self.path}"


class Favorite(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    listing_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("listings.id", ondelete="CASCADE"))
