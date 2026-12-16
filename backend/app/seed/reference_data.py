"""Справочники сайта: города с районами, рубрики и их характеристики. Повторный запуск ничего не дублирует."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import ListingAttributeType
from app.models import Category, CategoryListingAttribute, ListingAttribute, ListingAttributeOption, Location

LOCATIONS = [
    ("chisinau", "Chișinău", "Кишинёв", [
        ("chisinau-centru", "Centru", "Центр"),
        ("chisinau-botanica", "Botanica", "Ботаника"),
        ("chisinau-riscani", "Râșcani", "Рышкановка"),
        ("chisinau-ciocana", "Ciocana", "Чеканы"),
        ("chisinau-buiucani", "Buiucani", "Буюканы"),
    ]),
    ("balti", "Bălți", "Бельцы", []),
    ("cahul", "Cahul", "Кагул", []),
    ("ungheni", "Ungheni", "Унгены", []),
    ("orhei", "Orhei", "Орхей", []),
]


async def seed_reference_data(session: AsyncSession) -> None:
    await seed_locations(session)
    await seed_catalog(session)


async def seed_locations(session: AsyncSession) -> None:
    for position, (slug, name_ro, name_ru, districts) in enumerate(LOCATIONS):
        city = await _upsert(session, Location, slug, parent_id=None, name_ro=name_ro, name_ru=name_ru, position=position)
        for district_position, (district_slug, district_ro, district_ru) in enumerate(districts):
            await _upsert(
                session, Location, district_slug,
                parent_id=city.id, name_ro=district_ro, name_ru=district_ru, position=district_position,
            )


async def seed_catalog(session: AsyncSession) -> None:
    car_brand = await _select_attribute(session, "car-brand", "Marca", "Марка", ["Toyota", "BMW", "Mercedes-Benz", "Volkswagen", "Dacia"], is_brand=True)
    manufacture_year = await _number_attribute(session, "manufacture-year", "Anul fabricației", "Год выпуска")
    mileage = await _number_attribute(session, "mileage", "Rulaj", "Пробег", "km")
    rooms = await _select_attribute(session, "rooms", "Număr de camere", "Количество комнат", ["1", "2", "3", "4+"])
    total_area = await _number_attribute(session, "total-area", "Suprafața totală", "Общая площадь", "m²")
    phone_brand = await _select_attribute(session, "phone-brand", "Marca", "Марка", ["Apple", "Samsung", "Xiaomi"], is_brand=True)
    laptop_brand = await _select_attribute(
        session, "laptop-brand", "Marca", "Марка", ["Acer", "Asus", "Dell", "HP", "Lenovo", "Apple"], is_brand=True
    )

    transport = await _category(session, "transport", "Transport", "Транспорт", 0)
    cars = await _category(session, "cars", "Autoturisme", "Легковые автомобили", 0, transport)
    motorcycles = await _category(session, "motorcycles", "Motociclete", "Мотоциклы", 1, transport)
    real_estate = await _category(session, "real-estate", "Imobiliare", "Недвижимость", 1)
    apartments = await _category(session, "apartments", "Apartamente", "Квартиры", 0, real_estate)
    houses = await _category(session, "houses", "Case", "Дома", 1, real_estate)
    electronics = await _category(session, "electronics", "Electronice", "Электроника", 2)
    phones = await _category(session, "phones", "Telefoane", "Телефоны", 0, electronics)
    laptops = await _category(session, "laptops", "Laptopuri", "Ноутбуки", 1, electronics)

    await _link(session, cars, car_brand, position=0, is_required=True)
    await _link(session, cars, manufacture_year, position=1, is_required=True)
    await _link(session, cars, mileage, position=2)
    await _link(session, motorcycles, manufacture_year, position=0, is_required=True)
    await _link(session, motorcycles, mileage, position=1)
    await _link(session, apartments, rooms, position=0, is_required=True)
    await _link(session, apartments, total_area, position=1, is_required=True)
    await _link(session, houses, total_area, position=0, is_required=True)
    await _link(session, phones, phone_brand, position=0, is_required=True)
    await _link(session, laptops, laptop_brand, position=0, is_required=True)


async def _upsert[Record: (Category, Location, ListingAttribute)](
    session: AsyncSession, model: type[Record], slug: str, **values: Any
) -> Record:
    record = await session.scalar(select(model).where(model.slug == slug))
    if record is None:
        record = model(slug=slug)
        session.add(record)
    for column, value in values.items():
        setattr(record, column, value)
    await session.flush()
    return record


async def _category(
    session: AsyncSession, slug: str, name_ro: str, name_ru: str, position: int, parent: Category | None = None
) -> Category:
    return await _upsert(
        session, Category, slug,
        parent_id=parent.id if parent else None, name_ro=name_ro, name_ru=name_ru, position=position,
    )


async def _number_attribute(
    session: AsyncSession, slug: str, name_ro: str, name_ru: str, unit: str | None = None
) -> ListingAttribute:
    return await _upsert(
        session, ListingAttribute, slug, name_ro=name_ro, name_ru=name_ru, type=ListingAttributeType.NUMBER, unit=unit
    )


async def _select_attribute(
    session: AsyncSession, slug: str, name_ro: str, name_ru: str, options: list[str], is_brand: bool = False
) -> ListingAttribute:
    attribute = await _upsert(
        session, ListingAttribute, slug,
        name_ro=name_ro, name_ru=name_ru, type=ListingAttributeType.SELECT, is_brand=is_brand,
    )
    for position, value in enumerate(options):
        option = await session.scalar(
            select(ListingAttributeOption).where(
                ListingAttributeOption.listing_attribute_id == attribute.id, ListingAttributeOption.value_ro == value
            )
        )
        if option is None:
            option = ListingAttributeOption(listing_attribute_id=attribute.id, value_ro=value)
            session.add(option)
        option.value_ru = value
        option.position = position
    await session.flush()
    return attribute


async def _link(
    session: AsyncSession, category: Category, attribute: ListingAttribute, position: int, is_required: bool = False
) -> None:
    """Как syncWithoutDetaching: уже привязанную характеристику не трогаем."""
    already_linked = await session.scalar(
        select(CategoryListingAttribute).where(
            CategoryListingAttribute.category_id == category.id,
            CategoryListingAttribute.listing_attribute_id == attribute.id,
        )
    )
    if already_linked is None:
        session.add(CategoryListingAttribute(
            category_id=category.id, listing_attribute_id=attribute.id, position=position, is_required=is_required
        ))
        await session.flush()
