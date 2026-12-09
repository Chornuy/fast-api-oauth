from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from beanie import PydanticObjectId
from fastapi import FastAPI
from httpx import AsyncClient

from app.apps.user.models import User
from app.libs.jwt_auth.tokens import AccessToken

# Every endpoint in the users feature, with the request body it needs.
ENDPOINT_SPECS = [
    pytest.param("GET", "list_users", False, id="list"),
    pytest.param("POST", "user_create", False, id="create"),
    pytest.param("GET", "detail_users", True, id="detail"),
    pytest.param("PATCH", "user_update", True, id="update"),
    pytest.param("DELETE", "user_delete", True, id="delete"),
]


def create_payload(**overrides) -> dict:
    payload = {
        "email": f"created.{uuid4().hex[:8]}@example.com",
        "name": "Created User",
        "password1": "password123",
        "password2": "password123",
    }
    payload.update(overrides)
    return payload


def request_body(route_name: str) -> dict | None:
    if route_name == "user_create":
        return create_payload()
    if route_name == "user_update":
        return {}
    return None


def endpoint_path(fast_api: FastAPI, route_name: str, object_id: PydanticObjectId | None = None) -> str:
    if object_id is None:
        return str(fast_api.url_path_for(route_name))
    return str(fast_api.url_path_for(route_name, object_id=str(object_id)))


def access_token(email: str | None = None, *, expired: bool = False) -> str:
    token = AccessToken()

    if email is not None:
        token["username"] = email

    if expired:
        token.set_exp(
            from_time=datetime.utcnow() - timedelta(days=1),
            lifetime=timedelta(seconds=1),
        )

    return str(token)


def assert_has_no_password_fields(payload: dict) -> None:
    for field in ("password", "password1", "password2"):
        assert field not in payload


@pytest.mark.parametrize(("method", "route_name", "requires_id"), ENDPOINT_SPECS)
async def test_endpoint_requires_authentication(
    api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
    method: str,
    route_name: str,
    requires_id: bool,
):
    path = endpoint_path(fast_api, route_name, regular_user.id if requires_id else None)

    response = await api_client.request(method, path, json=request_body(route_name))

    assert response.status_code == 401


@pytest.mark.parametrize(("method", "route_name", "requires_id"), ENDPOINT_SPECS)
async def test_endpoint_rejects_regular_user(
    regularuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
    method: str,
    route_name: str,
    requires_id: bool,
):
    path = endpoint_path(fast_api, route_name, regular_user.id if requires_id else None)

    response = await regularuser_api_client.request(method, path, json=request_body(route_name))

    assert response.status_code == 403


async def test_list_users_rejects_malformed_token(api_client: AsyncClient, fast_api: FastAPI):
    response = await api_client.get(
        endpoint_path(fast_api, "list_users"),
        headers={"Authorization": "Bearer this-is-not-a-jwt"},
    )

    assert response.status_code == 401


async def test_list_users_rejects_expired_token(api_client: AsyncClient, fast_api: FastAPI):
    response = await api_client.get(
        endpoint_path(fast_api, "list_users"),
        headers={"Authorization": f"Bearer {access_token('someone@example.com', expired=True)}"},
    )

    assert response.status_code == 401


async def test_list_users_rejects_token_without_username_claim(api_client: AsyncClient, fast_api: FastAPI):
    response = await api_client.get(
        endpoint_path(fast_api, "list_users"),
        headers={"Authorization": f"Bearer {access_token()}"},
    )

    assert response.status_code == 401


async def test_list_users_rejects_token_for_deleted_user(api_client: AsyncClient, fast_api: FastAPI):
    response = await api_client.get(
        endpoint_path(fast_api, "list_users"),
        headers={"Authorization": f"Bearer {access_token('deleted.user@example.com')}"},
    )

    assert response.status_code == 401


async def test_super_user_fixture_is_a_verified_superuser(super_user: User):
    assert super_user.role == User.Roles.super_user
    assert super_user.verified is True


async def test_regular_user_fixture_is_a_verified_regular_user(regular_user: User):
    assert regular_user.role == User.Roles.user
    assert regular_user.verified is True


async def test_get_user_detail(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    response = await superuser_api_client.get(
        endpoint_path(fast_api, "detail_users", regular_user.id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(regular_user.id)
    assert "_id" not in body
    assert body["email"] == regular_user.email
    assert body["name"] == regular_user.name
    assert body["role"] == regular_user.role
    assert body["verified"] == regular_user.verified
    assert_has_no_password_fields(body)


async def test_get_user_detail_not_found(superuser_api_client: AsyncClient, fast_api: FastAPI):
    response = await superuser_api_client.get(
        endpoint_path(fast_api, "detail_users", PydanticObjectId()),
    )

    assert response.status_code == 404


async def test_get_user_detail_invalid_id(superuser_api_client: AsyncClient, fast_api: FastAPI):
    response = await superuser_api_client.get(
        f"{fast_api.url_path_for('detail_users', object_id='not-an-object-id')}",
    )

    # The project maps request validation errors to 400.
    assert response.status_code == 400


async def test_create_user(superuser_api_client: AsyncClient, fast_api: FastAPI):
    payload = create_payload()

    response = await superuser_api_client.post(
        endpoint_path(fast_api, "user_create"),
        json=payload,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"]
    assert "_id" not in body
    assert body["email"] == payload["email"]
    assert body["name"] == payload["name"]
    assert body["role"] == "user"
    assert body["verified"] is True
    assert_has_no_password_fields(body)

    user = await User.find_one(User.email == payload["email"])
    assert user is not None
    assert user.password != payload["password1"]
    assert user.password != "**********"
    assert user.verify_password(payload["password1"])


async def test_create_user_duplicate_email_returns_conflict(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    response = await superuser_api_client.post(
        endpoint_path(fast_api, "user_create"),
        json=create_payload(email=regular_user.email),
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"email": "not-an-email"}, id="invalid-email"),
        pytest.param({"password2": "different123"}, id="password-mismatch"),
        pytest.param({"password1": "short", "password2": "short"}, id="password-too-short"),
    ],
)
async def test_create_user_validation(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    overrides: dict,
):
    response = await superuser_api_client.post(
        endpoint_path(fast_api, "user_create"),
        json=create_payload(**overrides),
    )

    assert response.status_code == 400


async def test_update_user_name_only(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    original_email = regular_user.email
    original_created = regular_user.created

    response = await superuser_api_client.patch(
        endpoint_path(fast_api, "user_update", regular_user.id),
        json={"name": "Updated Name"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["name"] == "Updated Name"
    assert body["email"] == original_email
    assert_has_no_password_fields(body)

    updated_user = await User.get(regular_user.id)
    assert updated_user is not None
    assert updated_user.name == "Updated Name"
    assert updated_user.email == original_email
    # Mongo stores datetimes with millisecond precision.
    expected_created = original_created.replace(microsecond=original_created.microsecond // 1000 * 1000)
    assert updated_user.created == expected_created


async def test_update_user_email(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    new_email = f"updated.{uuid4().hex[:8]}@example.com"

    response = await superuser_api_client.patch(
        endpoint_path(fast_api, "user_update", regular_user.id),
        json={"email": new_email},
    )

    assert response.status_code == 200, response.text
    assert response.json()["email"] == new_email

    updated_user = await User.get(regular_user.id)
    assert updated_user is not None
    assert updated_user.email == new_email


async def test_update_user_invalid_role(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    response = await superuser_api_client.patch(
        endpoint_path(fast_api, "user_update", regular_user.id),
        json={"role": "not-a-role"},
    )

    assert response.status_code == 400


async def test_update_user_not_found(superuser_api_client: AsyncClient, fast_api: FastAPI):
    response = await superuser_api_client.patch(
        endpoint_path(fast_api, "user_update", PydanticObjectId()),
        json={"name": "Ghost"},
    )

    assert response.status_code == 404


async def test_delete_user(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    url = endpoint_path(fast_api, "user_delete", regular_user.id)

    response = await superuser_api_client.delete(url)

    assert response.status_code == 204
    assert response.content == b""
    assert await User.get(regular_user.id) is None

    response = await superuser_api_client.get(
        endpoint_path(fast_api, "detail_users", regular_user.id),
    )
    assert response.status_code == 404


async def test_delete_user_not_found(superuser_api_client: AsyncClient, fast_api: FastAPI):
    response = await superuser_api_client.delete(
        endpoint_path(fast_api, "user_delete", PydanticObjectId()),
    )

    assert response.status_code == 404


async def test_list_users_returns_users_without_passwords(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    regular_user: User,
):
    response = await superuser_api_client.get(endpoint_path(fast_api, "list_users"))

    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body["data"], list)
    assert body["data"]
    assert any(item["id"] == str(regular_user.id) for item in body["data"])
    for item in body["data"]:
        assert_has_no_password_fields(item)


async def test_list_users_returns_empty_page_for_no_matches(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
):
    response = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params={"name[eq]": f"no-such-user-{uuid4().hex}"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["data"] == []
    assert body["next"] is None


async def test_list_users_uses_default_page_size(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
):
    for index in range(12):
        await User.repository.create_user(
            email=f"default.{uuid4().hex[:8]}.{index:02d}@example.com",
            name="Default Page User",
            password="password123",
            verified=True,
        )

    response = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params={"name[eq]": "Default Page User"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["data"]) == 10
    assert body["next"] is not None


async def test_list_users_filters_by_email(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
):
    target = await User.repository.create_user(
        email=f"filter.{uuid4().hex[:8]}@example.com",
        name="Filter Target",
        password="password123",
        verified=True,
    )
    await User.repository.create_user(
        email=f"other.{uuid4().hex[:8]}@example.com",
        name="Filter Other",
        password="password123",
        verified=True,
    )

    response = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params={"email[eq]": target.email},
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert [item["email"] for item in data] == [target.email]


async def test_list_users_filters_by_verified(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
):
    await User.repository.create_user(
        email=f"verified.{uuid4().hex[:8]}@example.com",
        name="Verified",
        password="password123",
        verified=True,
    )
    unverified = await User.repository.create_user(
        email=f"unverified.{uuid4().hex[:8]}@example.com",
        name="Unverified",
        password="password123",
        verified=False,
    )

    response = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params={"verified[eq]": "false"},
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data
    assert all(item["verified"] is False for item in data)
    assert any(item["id"] == str(unverified.id) for item in data)


async def test_list_users_sorts_by_email(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
):
    marker = uuid4().hex[:8]
    emails = [f"sort.{marker}.{suffix}@example.com" for suffix in ("b", "a", "c")]
    for email in emails:
        await User.repository.create_user(
            email=email,
            name="Sort User",
            password="password123",
            verified=True,
        )

    ascending = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params=[("name[eq]", "Sort User"), ("sort", "email")],
    )
    descending = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params=[("name[eq]", "Sort User"), ("sort", "-email")],
    )

    assert ascending.status_code == 200, ascending.text
    assert descending.status_code == 200, descending.text
    assert [item["email"] for item in ascending.json()["data"]] == sorted(emails)
    assert [item["email"] for item in descending.json()["data"]] == sorted(emails, reverse=True)


async def test_list_users_paginates_with_cursor(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
):
    marker = uuid4().hex[:8]
    created_ids = set()
    for index in range(25):
        user = await User.repository.create_user(
            email=f"page.{marker}.{index:02d}@example.com",
            name="Page User",
            password="password123",
            verified=True,
        )
        created_ids.add(str(user.id))

    collected_ids: list[str] = []
    next_cursor = None
    pages = 0

    while True:
        params = {"name[eq]": "Page User", "size": 10}
        if next_cursor is not None:
            params["cursor"] = next_cursor

        response = await superuser_api_client.get(
            endpoint_path(fast_api, "list_users"),
            params=params,
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert len(body["data"]) <= 10
        collected_ids.extend(item["id"] for item in body["data"])
        pages += 1

        next_cursor = body["next"]
        if next_cursor is None:
            break

        assert pages < 10, "pagination did not terminate"

    assert pages == 3
    assert len(collected_ids) == len(set(collected_ids)) == len(created_ids)
    assert set(collected_ids) == created_ids


@pytest.mark.parametrize("size", [0, 101])
async def test_list_users_rejects_invalid_page_size(
    superuser_api_client: AsyncClient,
    fast_api: FastAPI,
    size: int,
):
    response = await superuser_api_client.get(
        endpoint_path(fast_api, "list_users"),
        params={"size": size},
    )

    assert response.status_code == 400


async def test_user_routes_are_wrapped_with_session_and_transaction(fast_api: FastAPI):
    expected_routes = {"list_users", "user_create", "user_update", "user_delete"}
    routes = {
        route.name: route
        for route in fast_api.routes
        if getattr(route, "path", "").startswith("/users") and route.name in expected_routes
    }

    assert set(routes) == expected_routes

    for name, route in routes.items():
        assert hasattr(route.endpoint, "__wrapped__"), (
            f"Route {name} is not wrapped by auto_session/transaction.atomic. "
            "The @router decorator must be the outermost decorator."
        )
