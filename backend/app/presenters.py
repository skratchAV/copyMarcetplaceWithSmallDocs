"""Как сущности выглядят в ответах API: те же поля, что фронт описал в src/lib/api/types.ts."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from app.enums import ListingAttributeType
from app.locale import translated
from app.models import (
    Category,
    CategoryListingAttribute,
    Conversation,
    Listing,
    ListingAttributeValue,
    Location,
    Message,
    User,
)


def json_datetime(moment: datetime | None) -> str | None:
    return None if moment is None else moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def json_date(moment: datetime | None) -> str | None:
    return None if moment is None else moment.astimezone(UTC).date().isoformat()


def tree_node(node: Category | Location) -> dict[str, Any]:
    return {"id": node.id, "slug": node.slug, "name": translated(node, "name"), "parent_id": node.parent_id}


def nested_tree(nodes: Iterable[Category | Location]) -> list[dict[str, Any]]:
    """Узлы без родителя в выборке становятся корнями; дети неактивной рубрики в дерево не попадают."""
    children_by_parent: dict[int | None, list[Category | Location]] = defaultdict(list)
    for node in nodes:
        children_by_parent[node.parent_id].append(node)

    def with_children(node: Category | Location) -> dict[str, Any]:
        return {**tree_node(node), "children": [with_children(child) for child in children_by_parent[node.id]]}

    return [with_children(root) for root in children_by_parent[None]]


def category_details(
    category: Category,
    breadcrumbs: list[Category],
    active_children: list[Category],
    accepts_listings: bool,
) -> dict[str, Any]:
    return {
        "id": category.id,
        "slug": category.slug,
        "name": translated(category, "name"),
        "accepts_listings": accepts_listings,
        "breadcrumbs": [
            {"id": crumb.id, "slug": crumb.slug, "name": translated(crumb, "name")} for crumb in breadcrumbs
        ],
        "children": [tree_node(child) for child in active_children],
        "listing_attributes": [category_attribute(link) for link in category.attribute_links],
    }


def category_attribute(link: CategoryListingAttribute) -> dict[str, Any]:
    attribute = link.attribute
    return {
        "id": attribute.id,
        "slug": attribute.slug,
        "name": translated(attribute, "name"),
        "type": attribute.type,
        "unit": attribute.unit,
        "is_required": link.is_required,
        "is_filterable": link.is_filterable,
        "options": [{"id": option.id, "label": translated(option, "value")} for option in attribute.options],
    }


def current_user(user: User) -> dict[str, Any]:
    """Профиль вошедшего пользователя — только для него самого."""
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "locale": user.locale,
        "role": user.role,
        "member_since": json_date(user.created_at),
    }


def public_user(user: User) -> dict[str, Any]:
    """Автор объявления глазами посетителя: без email и телефона."""
    return {"id": user.id, "name": user.name, "member_since": json_date(user.created_at)}


def listing_price(listing: Listing) -> dict[str, Any]:
    return {"amount": listing.price, "currency": listing.currency, "type": listing.price_type}


def listing_summary(listing: Listing, *, is_favorite: bool = False) -> dict[str, Any]:
    """Объявление в ленте каталога: только то, что видно в плитке."""
    cover = listing.cover_image
    return {
        "id": listing.id,
        "title": listing.title,
        "offer_type": listing.offer_type,
        "price": listing_price(listing),
        "category_id": listing.category_id,
        "author_id": listing.user_id,
        "location": tree_node(listing.location),
        "cover_url": cover.url if cover else None,
        "is_favorite": is_favorite,
        "published_at": json_datetime(listing.published_at),
    }


def own_listing(listing: Listing, now: datetime) -> dict[str, Any]:
    """Объявление в личном кабинете автора: со статусом, сроком публикации и просмотрами."""
    return {
        **listing_summary(listing),
        "status": listing.status,
        "is_visible_in_catalog": listing.is_visible_in_catalog(now),
        "views_count": listing.views_count,
        "expires_at": json_datetime(listing.expires_at),
    }


def listing_card(listing: Listing, *, is_favorite: bool = False) -> dict[str, Any]:
    return {
        "id": listing.id,
        "title": listing.title,
        "description": listing.description,
        "offer_type": listing.offer_type,
        "status": listing.status,
        "price": listing_price(listing),
        "category": tree_node(listing.category),
        "location": tree_node(listing.location),
        "author": public_user(listing.author),
        "images": [{"id": image.id, "url": image.url} for image in listing.images],
        "attributes": [attribute_value(value) for value in listing.attribute_values],
        "views_count": listing.views_count,
        "published_at": json_datetime(listing.published_at),
        "expires_at": json_datetime(listing.expires_at),
        "is_favorite": is_favorite,
    }


def attribute_value(value: ListingAttributeValue) -> dict[str, Any]:
    """Характеристика объявления в готовом для показа виде: «Пробег: 120000 km»."""
    attribute = value.listing_attribute
    match attribute.type:
        case ListingAttributeType.SELECT:
            shown = translated(value.option, "value") if value.option else None
        case ListingAttributeType.NUMBER:
            shown = None if value.value_number is None else float(value.value_number)
        case ListingAttributeType.TEXT:
            shown = value.value_text
        case ListingAttributeType.BOOLEAN:
            shown = value.value_boolean
    return {
        "slug": attribute.slug,
        "name": translated(attribute, "name"),
        "type": attribute.type,
        "unit": attribute.unit,
        "option_id": value.listing_attribute_option_id,
        "value": shown,
    }


def chat_message(message: Message, viewer_id: int) -> dict[str, Any]:
    return {
        "id": message.id,
        "body": message.body,
        "created_at": json_datetime(message.created_at),
        "is_mine": message.sender_id == viewer_id,
    }


def conversation_summary(
    conversation: Conversation, viewer_id: int, last_message: Message | None, unread_count: int, now: datetime
) -> dict[str, Any]:
    """Диалог глазами одного из участников; объявление может быть уже снято или удалено."""
    listing = conversation.listing
    is_buyer = conversation.buyer_id == viewer_id
    counterpart = conversation.seller if is_buyer else conversation.buyer
    cover = listing.cover_image
    return {
        "id": conversation.id,
        "role": "buyer" if is_buyer else "seller",
        "listing": {
            "id": listing.id,
            "title": listing.title,
            "cover_url": cover.url if cover else None,
            "is_deleted": listing.deleted_at is not None,
        },
        "counterpart": {"id": counterpart.id, "name": counterpart.name},
        "last_message": None
        if last_message is None
        else {
            "body": last_message.body,
            "created_at": json_datetime(last_message.created_at),
            "is_mine": last_message.sender_id == viewer_id,
        },
        "unread_count": unread_count,
        "can_reply": listing.is_visible_in_catalog(now),
    }
