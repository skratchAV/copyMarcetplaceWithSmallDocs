from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import ListingStatus
from app.models import User
from tests.factories import DRAFT, TEST_PASSWORD, make_listing, make_token, make_user


async def signed_in(session: AsyncSession, user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {await make_token(session, user)}"}


async def test_user_renames_self_without_password(client: AsyncClient, session: AsyncSession) -> None:
    user = await make_user(session, name="Ion")
    headers = await signed_in(session, user)

    response = await client.patch("/api/me", json={"name": "Ion Popescu", "locale": "ru"}, headers=headers)

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Ion Popescu"
    assert response.json()["data"]["locale"] == "ru"
    assert (await client.get("/api/me", headers=headers)).json()["data"]["name"] == "Ion Popescu"


async def test_changing_login_contacts_requires_current_password(client: AsyncClient, session: AsyncSession) -> None:
    user = await make_user(session)
    headers = await signed_in(session, user)
    new_contacts = {"email": "new@example.com", "phone": "+37369999999"}

    without_password = await client.patch("/api/me", json=new_contacts, headers=headers)
    wrong_password = await client.patch("/api/me", json={**new_contacts, "current_password": "wrong"}, headers=headers)
    accepted = await client.patch("/api/me", json={**new_contacts, "current_password": TEST_PASSWORD}, headers=headers)

    assert (without_password.status_code, wrong_password.status_code) == (422, 422)
    assert "current_password" in without_password.json()["errors"]
    assert accepted.status_code == 200
    assert accepted.json()["data"]["email"] == "new@example.com"
    login = await client.post("/api/auth/login", json={"login": "+37369999999", "password": TEST_PASSWORD})
    assert login.status_code == 200


async def test_resending_own_contacts_needs_no_password(client: AsyncClient, session: AsyncSession) -> None:
    user = await make_user(session)
    headers = await signed_in(session, user)

    response = await client.patch(
        "/api/me", json={"name": "Same contacts", "email": user.email, "phone": user.phone}, headers=headers
    )

    assert response.status_code == 200


async def test_cannot_take_contacts_of_another_user(client: AsyncClient, session: AsyncSession) -> None:
    other = await make_user(session)
    headers = await signed_in(session, await make_user(session))

    response = await client.patch(
        "/api/me", json={"email": other.email, "phone": other.phone, "current_password": TEST_PASSWORD}, headers=headers
    )

    assert response.status_code == 422
    assert {"email", "phone"} <= response.json()["errors"].keys()


async def test_profile_update_validates_fields_and_ignores_role(client: AsyncClient, session: AsyncSession) -> None:
    headers = await signed_in(session, await make_user(session))

    invalid = await client.patch("/api/me", json={"name": "", "phone": "069123456", "locale": "en"}, headers=headers)
    role = await client.patch("/api/me", json={"role": "admin"}, headers=headers)

    assert invalid.status_code == 422
    assert {"name", "phone", "locale"} <= invalid.json()["errors"].keys()
    assert role.status_code == 200
    assert role.json()["data"]["role"] == "user"


async def test_guest_cannot_update_profile_or_see_own_listings(client: AsyncClient) -> None:
    assert (await client.patch("/api/me", json={"name": "x"})).status_code == 401
    assert (await client.get("/api/me/listings")).status_code == 401


async def test_own_listings_include_hidden_ones_but_not_deleted_or_foreign(
    client: AsyncClient, session: AsyncSession
) -> None:
    author = await make_user(session)
    active = await make_listing(session, author=author)
    draft = await make_listing(session, author=author, **DRAFT)
    expired = await make_listing(session, author=author, expires_at=datetime.now(UTC) - timedelta(days=1))
    await make_listing(session, author=author, deleted_at=datetime.now(UTC))
    await make_listing(session)

    response = await client.get("/api/me/listings", headers=await signed_in(session, author))

    assert response.status_code == 200
    shown = {item["id"]: item for item in response.json()["data"]}
    assert shown.keys() == {active.id, draft.id, expired.id}
    assert shown[active.id]["is_visible_in_catalog"] is True
    assert shown[draft.id]["status"] == ListingStatus.DRAFT
    assert shown[expired.id]["is_visible_in_catalog"] is False
    assert response.json()["meta"]["total"] == 3
