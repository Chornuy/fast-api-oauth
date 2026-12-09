from uuid import uuid4

import pytest
from beanie import PydanticObjectId
from beanie.exceptions import DocumentNotFound

from app.apps.user.models import User
from app.core.auth.password_generator import verify_password


def test_make_password_is_a_hash() -> None:
    password = "password123"

    hashed = User.make_password(password)

    assert hashed != password
    assert verify_password(hashed, password)


async def test_create_user_hashes_password(clear_db):
    password = "password123"

    user = await User.repository.create_user(
        email=f"repository.{uuid4().hex[:8]}@example.com",
        name="Repository User",
        password=password,
        verified=True,
    )

    assert user.id is not None
    assert user.password != password
    assert user.password != "**********"
    assert user.verify_password(password)

    stored_user = await User.get(user.id)
    assert stored_user is not None
    assert stored_user.verify_password(password)


async def test_create_user_keeps_role_and_verification(clear_db):
    user = await User.repository.create_user(
        email=f"super.{uuid4().hex[:8]}@example.com",
        password="password123",
        role=User.Roles.super_user,
        verified=True,
    )

    assert user.role == User.Roles.super_user
    assert user.verified is True


async def test_create_superuser_saves_a_verified_superuser(clear_db):
    email = f"created.super.{uuid4().hex[:8]}@example.com"
    password = "password123"

    user = await User.repository.create_superuser(email=email, password=password)

    assert user.id is not None
    assert user.email == email
    assert user.role == User.Roles.super_user
    assert user.verified is True
    assert user.verify_password(password)

    stored_user = await User.get(user.id)
    assert stored_user is not None
    assert stored_user.role == User.Roles.super_user
    assert stored_user.verified is True


async def test_get_by_id_raises_for_unknown_user(clear_db):
    with pytest.raises(DocumentNotFound):
        await User.repository.get_by_id(PydanticObjectId())
