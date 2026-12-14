from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"


class OfferType(StrEnum):
    """Что автор объявления хочет сделать: продать, купить, сдать в аренду и т.д."""

    SELL = "sell"
    BUY = "buy"
    RENT_OUT = "rent_out"
    RENT_IN = "rent_in"
    EXCHANGE = "exchange"
    GIVE_AWAY = "give_away"


class Currency(StrEnum):
    MDL = "MDL"
    EUR = "EUR"
    USD = "USD"


class PriceType(StrEnum):
    FIXED = "fixed"
    NEGOTIABLE = "negotiable"
    FREE = "free"


class ListingStatus(StrEnum):
    """Жизненный цикл объявления: черновик → модерация → активно/отклонено → истекло/продано."""

    DRAFT = "draft"
    MODERATION = "moderation"
    ACTIVE = "active"
    REJECTED = "rejected"
    EXPIRED = "expired"
    SOLD = "sold"


class ListingAttributeType(StrEnum):
    """Определяет, в какой колонке listing_attribute_values хранится значение характеристики."""

    SELECT = "select"
    NUMBER = "number"
    TEXT = "text"
    BOOLEAN = "boolean"

    @property
    def value_column(self) -> str:
        return {
            ListingAttributeType.SELECT: "listing_attribute_option_id",
            ListingAttributeType.NUMBER: "value_number",
            ListingAttributeType.TEXT: "value_text",
            ListingAttributeType.BOOLEAN: "value_boolean",
        }[self]
