from typing import TYPE_CHECKING

from beanie import PydanticObjectId

from app.libs.beanie_odm_ext.exceptions import ObjectNotFoundError
from app.libs.beanie_odm_ext.repository import BaseRepository

if TYPE_CHECKING:
    from app.apps.user.models import User


class UserRepository(BaseRepository["User"]):
    async def ger_user_by_email(self, email: str):
        """

        Args:
            email:

        Returns:

        """
        return await self.get_document().find_one(self.get_document().email == email)

    async def get_by_id(self, object_id: PydanticObjectId) -> "User":
        """

        Args:
            object_id:

        Returns:

        """
        return await self.find_one_or_error(self.get_document().id == object_id)

    async def create_user(self, **kwargs) -> "User":
        """

        Args:
            **kwargs:

        Returns:

        """
        if password := kwargs.get("password"):
            kwargs["password"] = self.get_document().make_password(password)

        model_object = self.get_document()(**kwargs)
        await model_object.save()
        return model_object

    async def reset_password_by_email(self, password: str, email: str) -> "User":
        """

        Args:
            password:
            email:

        Returns:

        """
        user = await self.ger_user_by_email(email)
        if not user:
            raise ObjectNotFoundError()

        user.password = self.get_document().make_password(password)
        await user.save()

        return user

    async def create_superuser(self, email: str, password: str) -> "User":
        """

        Args:
            email:
            password:

        Returns:

        """
        user = self.get_document()(
            email=email,
            password=self.get_document().make_password(password),
            role=self.get_document().Roles.super_user,
            verified=True,
        )
        await user.save()
        return user
