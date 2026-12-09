from datetime import datetime

from beanie import PydanticObjectId
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.apps.registration.api.schemas import PasswordConfirmSchemeMixin
from app.apps.user.models import User


class UserResponseScheme(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    id: PydanticObjectId = Field(alias="_id", serialization_alias="id")
    email: str
    name: str | None
    verified: bool
    role: User.Roles
    created: datetime
    updated: datetime


class UserCreateScheme(PasswordConfirmSchemeMixin):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    email: EmailStr = Field(max_length=200)
    name: str | None = Field(max_length=200)
    verified: bool = Field(default=True)
    role: User.Roles = Field(default=User.Roles.user)


class UserUpdateScheme(BaseModel):
    email: EmailStr | None = Field(max_length=200, default=None)
    name: str | None = Field(max_length=200, default=None)
    verified: bool | None = Field(default=True)
    role: User.Roles | None = Field(default=User.Roles.user)
