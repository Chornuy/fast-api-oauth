from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi_filters import FilterField, FilterSet, SortingValues, create_filters_from_set, create_sorting
from fastapi_filters.ext.beanie import apply_filters_and_sorting
from fastapi_pagination.ext.beanie import apaginate
from starlette.status import HTTP_204_NO_CONTENT

from app.apps.user.api.schemes import UserCreateScheme, UserResponseScheme, UserUpdateScheme
from app.apps.user.models import User
from app.core.dependency.security import user_should_be_super_user
from app.core.pagination.paginations import CustomCursorPage
from app.libs.beanie_odm_ext import transaction
from app.libs.beanie_odm_ext.session import auto_session

router = APIRouter(tags=["users"], dependencies=[Depends(user_should_be_super_user)])


class UserFilters(FilterSet):
    name: FilterField[str]
    email: FilterField[str]
    verified: FilterField[bool]


@router.get("", tags=["user-list"], response_model=CustomCursorPage[UserResponseScheme])
@auto_session
async def list_users(
    filters: UserFilters = Depends(create_filters_from_set(UserFilters)),  # noqa: B008
    sorting: SortingValues = Depends(create_sorting("email", "created", "updated", "id")),  # noqa: B008
) -> list[UserResponseScheme]:
    """"""
    query = User.find({})
    query = apply_filters_and_sorting(
        query,
        filters,
        sorting,
    )

    return await apaginate(query, projection_model=UserResponseScheme)


@router.get("/{object_id}", tags=["user-detail"], response_model=UserResponseScheme)
@auto_session
async def detail_users(user: Annotated[User, Depends(User.repository.get_by_id)]) -> User:
    """

    Args:
        user:

    Returns:

    """
    return user


@router.post("", tags=["user-create"], response_model=UserResponseScheme)
@auto_session
@transaction.atomic
async def user_create(user_create_data: UserCreateScheme) -> User:
    """"""
    data = user_create_data.model_dump(exclude={"password", "password2"})
    data["password"] = user_create_data.password.get_secret_value()
    return await User.repository.create_user(**data)


@router.patch("/{object_id}", tags=["user-update"], response_model=UserResponseScheme)
@auto_session
@transaction.atomic
async def user_update(
    user: Annotated[User, Depends(User.repository.get_by_id)],
    user_update_data: UserUpdateScheme,
) -> User:
    """"""

    updates = user_update_data.model_dump(exclude_unset=True)
    await user.set(updates)
    return user


@router.delete("/{object_id}", tags=["user-delete"], status_code=HTTP_204_NO_CONTENT)
@auto_session
@transaction.atomic
async def user_delete(user: Annotated[User, Depends(User.repository.get_by_id)]) -> None:
    """"""
    await user.delete()
