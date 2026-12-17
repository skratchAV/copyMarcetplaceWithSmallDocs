from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AccessToken
from tests.factories import TEST_PASSWORD, make_token, make_user

VALID_REGISTRATION = {
    "name": "Ion Popescu",
    "email": "ion@example.com",
    "phone": "+37369123456",
    "password": "secret-password",
    "password_confirmation": "secret-password",
}


async def test_registration_returns_token_that_opens_profile(client: AsyncClient) -> None:
    response = await client.post("/api/auth/register", json=VALID_REGISTRATION)

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "ion@example.com"
    assert response.json()["user"]["role"] == "user"
    profile = await client.get("/api/me", headers={"Authorization": f"Bearer {response.json()['token']}"})
    assert profile.status_code == 200
    assert profile.json()["data"]["phone"] == "+37369123456"


async def test_registration_rejects_foreign_phone_and_taken_email(client: AsyncClient, session: AsyncSession) -> None:
    await make_user(session, email="ion@example.com")

    response = await client.post("/api/auth/register", json={**VALID_REGISTRATION, "phone": "0691234567"})

    assert response.status_code == 422
    assert {"phone", "email"} <= response.json()["errors"].keys()


async def test_registration_requires_matching_confirmation(client: AsyncClient) -> None:
    response = await client.post("/api/auth/register", json={**VALID_REGISTRATION, "password_confirmation": "other"})

    assert response.status_code == 422
    assert "password" in response.json()["errors"]


async def test_registration_ignores_role_from_request(client: AsyncClient) -> None:
    response = await client.post("/api/auth/register", json={**VALID_REGISTRATION, "role": "admin"})

    assert response.status_code == 201
    assert response.json()["user"]["role"] == "user"


async def test_empty_locale_falls_back_to_romanian(client: AsyncClient) -> None:
    response = await client.post("/api/auth/register", json={**VALID_REGISTRATION, "locale": None})

    assert response.status_code == 201
    assert response.json()["user"]["locale"] == "ro"


async def test_user_can_log_in_by_email_or_phone(client: AsyncClient, session: AsyncSession) -> None:
    user = await make_user(session, phone="+37369000001")

    for login in (user.email, user.phone):
        response = await client.post("/api/auth/login", json={"login": login, "password": TEST_PASSWORD})
        assert response.status_code == 200
        assert response.json()["token"]
        assert response.json()["user"]["id"] == user.id


async def test_wrong_password_is_rejected(client: AsyncClient, session: AsyncSession) -> None:
    user = await make_user(session)

    response = await client.post("/api/auth/login", json={"login": user.email, "password": "wrong"})

    assert response.status_code == 422
    assert "login" in response.json()["errors"]


async def test_too_many_login_attempts_are_throttled(client: AsyncClient) -> None:
    attempts = [await client.post("/api/auth/login", json={"login": "x@example.com", "password": "x"}) for _ in range(7)]

    assert [response.status_code for response in attempts] == [422] * 6 + [429]
    assert "Retry-After" in attempts[-1].headers


async def test_logout_revokes_current_token(client: AsyncClient, session: AsyncSession) -> None:
    token = await make_token(session, await make_user(session))

    response = await client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 204
    assert await session.scalar(select(func.count()).select_from(AccessToken)) == 0


async def test_profile_requires_authentication(client: AsyncClient) -> None:
    assert (await client.get("/api/me")).status_code == 401
    assert (await client.get("/api/me", headers={"Authorization": "Bearer forged"})).status_code == 401


async def test_login_throttling_is_per_account_not_per_host(client: AsyncClient) -> None:
    for _ in range(6):
        await client.post("/api/auth/login", json={"login": "first@example.com", "password": "x"})

    other = await client.post("/api/auth/login", json={"login": "second@example.com", "password": "x"})
    same = await client.post("/api/auth/login", json={"login": "first@example.com", "password": "x"})

    assert other.status_code == 422
    assert same.status_code == 429


async def test_login_throttling_ignores_case_and_whitespace_of_the_account(client: AsyncClient) -> None:
    for _ in range(6):
        await client.post("/api/auth/login", json={"login": "first@example.com", "password": "x"})

    response = await client.post("/api/auth/login", json={"login": "  First@Example.com ", "password": "x"})

    assert response.status_code == 429


async def test_registration_throttling_is_per_email(client: AsyncClient) -> None:
    for _ in range(6):
        await client.post("/api/auth/register", json={"email": "first@example.com"})

    other = await client.post("/api/auth/register", json={"email": "second@example.com"})
    same = await client.post("/api/auth/register", json={"email": "first@example.com"})

    assert other.status_code == 422
    assert same.status_code == 429
