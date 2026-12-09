import itertools
import uuid

from polyfactory import Ignore
from polyfactory.factories.beanie_odm_factory import BeanieDocumentFactory

from app.apps.user.models import User


class UserFactory(BeanieDocumentFactory):
    __model__ = User

    id = Ignore()
    _seq = itertools.count(1)

    @classmethod
    def email(cls) -> str:
        seq_num = next(cls._seq)
        short_id = uuid.uuid4().hex[:8]
        # Stays well below max_length=200
        return f"user.{seq_num}.{short_id}@example.com"

    @classmethod
    def password(cls) -> str:
        raw_password = cls.__faker__.password(length=16)
        return User.make_password(raw_password)


TEST_SUPERUSER_PASSWORD = "supertest12345678!"
TEST_SUPERUSER_EMAIL = "testsuperuser@gmail.com"


class SuperUserFactory(UserFactory):
    email: str = TEST_SUPERUSER_EMAIL
    verified: bool = True
    role: str = User.Roles.super_user

    @classmethod
    def password(cls) -> str:
        return User.make_password(TEST_SUPERUSER_PASSWORD)


TEST_USER_PASSWORD = "testregular12345678!"
TEST_USER_EMAIL = "testregularuser@gmail.com"


class RegularUserFactory(UserFactory):
    email: str = TEST_USER_EMAIL
    verified: bool = True
    role: str = User.Roles.user

    @classmethod
    def password(cls) -> str:
        return User.make_password(TEST_USER_PASSWORD)
