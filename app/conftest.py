from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.app_bootstrap import bootstrap
from app.apps.oauth.services.oauth_manager import oauth_manager
from app.apps.user.models import User
from app.apps.user.tests.factories import RegularUserFactory, SuperUserFactory, UserFactory
from app.libs.managment import get_fast_api_app
from app.libs.managment.conf import settings

TEST_USER_EMAIL = "test@gmail.com"
TEST_USER_PASS = "qw123321"


@pytest.fixture(scope="session")
def base_dir():
    return Path(__file__).parent.parent


@pytest.fixture(scope="session")
def app_bootstrap():
    return bootstrap


@pytest_asyncio.fixture(scope="function")
async def fast_api() -> AsyncGenerator[FastAPI, None]:
    fastapi = get_fast_api_app()
    async with LifespanManager(fastapi, startup_timeout=100, shutdown_timeout=100):
        yield fastapi


@pytest_asyncio.fixture(scope="function")
async def persistent_user(clear_db, fast_api: FastAPI) -> User:
    existing_user = await User.find_one(User.email == TEST_USER_EMAIL)
    if existing_user:
        return existing_user

    return await UserFactory.create_async(
        password=UserFactory.__model__.make_password(TEST_USER_PASS),
        email=TEST_USER_EMAIL,
    )


@pytest_asyncio.fixture(scope="function")
async def api_client(clear_db, fast_api: FastAPI):
    """api client fixture."""
    server_name = "https://localhost"
    async with AsyncClient(transport=ASGITransport(app=fast_api), base_url=server_name) as ac:
        yield ac


@pytest_asyncio.fixture
async def super_user(clear_db, fast_api) -> User:
    return await SuperUserFactory.create_async()


@pytest_asyncio.fixture
async def regular_user(clear_db, fast_api) -> User:
    return await RegularUserFactory.create_async()


@pytest_asyncio.fixture
async def regular_user_tokens(regular_user: User) -> dict[str, str]:
    return await oauth_manager.token_manager.create_token_pair(regular_user)


@pytest_asyncio.fixture
async def super_user_tokens(super_user: User) -> dict[str, str]:
    return await oauth_manager.token_manager.create_token_pair(super_user)


@pytest_asyncio.fixture
async def super_user_headers(super_user_tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {super_user_tokens['access_token']}"}


@pytest_asyncio.fixture
async def user_headers(regular_user_tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {regular_user_tokens['access_token']}"}


@pytest_asyncio.fixture(scope="function")
async def superuser_api_client(clear_db: None, super_user_headers: dict[str, str], fast_api: FastAPI):
    """api client fixture."""
    server_name = "https://localhost"
    async with AsyncClient(
        transport=ASGITransport(app=fast_api), base_url=server_name, headers=super_user_headers
    ) as ac:
        yield ac


@pytest_asyncio.fixture(scope="function")
async def regularuser_api_client(clear_db: None, user_headers: dict[str, str], fast_api: FastAPI):
    """api client fixture."""
    server_name = "https://localhost"
    async with AsyncClient(transport=ASGITransport(app=fast_api), base_url=server_name, headers=user_headers) as ac:
        yield ac


async def _clear_database() -> None:
    # Safety guard: never run this against a real database.
    assert settings.MONGO_DB_NAME == "test_db", f"Refusing to clear non-test database: {settings.MONGO_DB_NAME}"

    for model in bootstrap.context["beanie_models"]:
        await model.get_pymongo_collection().delete_many({})


@pytest_asyncio.fixture(scope="function")
async def clear_db(fast_api: FastAPI) -> AsyncGenerator[None, None]:
    await _clear_database()
    yield
    await _clear_database()
