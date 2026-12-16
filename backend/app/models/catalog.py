"""Справочники каталога: рубрики, местоположения и характеристики объявлений по рубрикам."""

from __future__ import annotations

from sqlalchemy import BigInteger, Boolean, ForeignKey, Integer, String, UniqueConstraint, false, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import ListingAttributeType
from app.models.base import Base, IdPrimaryKey, Timestamps, string_enum


class Location(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "locations"

    parent_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("locations.id", ondelete="CASCADE"))
    slug: Mapped[str] = mapped_column(String(255), unique=True)
    name_ro: Mapped[str] = mapped_column(String(255))
    name_ru: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class Category(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "categories"

    parent_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("categories.id", ondelete="CASCADE"))
    slug: Mapped[str] = mapped_column(String(255), unique=True)
    name_ro: Mapped[str] = mapped_column(String(255))
    name_ru: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())

    attribute_links: Mapped[list[CategoryListingAttribute]] = relationship(
        back_populates="category",
        order_by="CategoryListingAttribute.position",
        lazy="raise",
    )


class ListingAttribute(IdPrimaryKey, Timestamps, Base):
    """Характеристика объявления («Марка», «Пробег»); у каждой рубрики свой набор."""

    __tablename__ = "listing_attributes"

    slug: Mapped[str] = mapped_column(String(255), unique=True)
    name_ro: Mapped[str] = mapped_column(String(255))
    name_ru: Mapped[str] = mapped_column(String(255))
    type: Mapped[ListingAttributeType] = mapped_column(string_enum(ListingAttributeType))
    unit: Mapped[str | None] = mapped_column(String(20))
    is_brand: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())

    options: Mapped[list[ListingAttributeOption]] = relationship(
        back_populates="listing_attribute",
        order_by="(ListingAttributeOption.position, ListingAttributeOption.id)",
        lazy="raise",
    )


class ListingAttributeOption(IdPrimaryKey, Timestamps, Base):
    __tablename__ = "listing_attribute_options"

    listing_attribute_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("listing_attributes.id", ondelete="CASCADE")
    )
    value_ro: Mapped[str] = mapped_column(String(255))
    value_ru: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    listing_attribute: Mapped[ListingAttribute] = relationship(back_populates="options", lazy="raise")


class CategoryListingAttribute(IdPrimaryKey, Base):
    """Характеристика в конкретной рубрике: обязательна ли она и есть ли по ней фильтр."""

    __tablename__ = "category_listing_attribute"
    __table_args__ = (UniqueConstraint("category_id", "listing_attribute_id"),)

    category_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("categories.id", ondelete="CASCADE"))
    listing_attribute_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("listing_attributes.id", ondelete="CASCADE")
    )
    is_required: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_filterable: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    category: Mapped[Category] = relationship(back_populates="attribute_links", lazy="raise")
    attribute: Mapped[ListingAttribute] = relationship(lazy="raise")
