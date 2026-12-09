from datetime import datetime
from enum import StrEnum
from typing import Annotated, ClassVar

from beanie import Indexed, Insert, Update, before_event
from pydantic import EmailStr, Field

from app.apps.user.repository import UserRepository
from app.core.auth.password_generator import make_password, verify_password
from app.libs.beanie_odm_ext.document_repository import DocumentRepository


class User(DocumentRepository):
    class Roles(StrEnum):
        super_user = "superuser"
        user = "user"

    name: str | None | None = Field(max_length=200, default=None)
    email: Annotated[EmailStr, Indexed(unique=True)] = Field(max_length=200)
    password: str = Field(max_length=200)
    verified: bool = False
    role: Roles = Roles.user
    created: datetime = Field(default_factory=datetime.now)
    updated: datetime = Field(default_factory=datetime.now)

    repository: ClassVar = UserRepository()

    @staticmethod
    def make_password(password: str) -> str:
        """Make password

        Args:
            password (str): password

        Returns:
            str: password
        """
        return make_password(password)

    def verify_password(self, password: str) -> bool:
        """

        Args:
            password:

        Returns:

        """
        return verify_password(self.password, password)

    @before_event(Insert, Update)
    def updated_datetime(self):
        """

        Returns:

        """
        self.updated = datetime.now()

    class Settings:
        name = "user"
