from pydantic import BaseModel, EmailStr, Field, field_serializer, model_validator

from app.core.pydantic.fields import PasswordSecret


class UserEmailScheme(BaseModel):
    email: EmailStr = Field(title="User email")


class PasswordSchemeMixin(BaseModel):
    password: PasswordSecret = Field(min_length=8, max_length=20, alias="password1")

    @field_serializer("password", when_used="always")
    def _serialize_password(self, value: PasswordSecret) -> str:
        return str(value)


class PasswordConfirmSchemeMixin(PasswordSchemeMixin):
    password2: PasswordSecret = Field(min_length=8, max_length=20)

    @model_validator(mode="after")
    def validate_two_passwords(self) -> "PasswordSchemeMixin":
        """

        Returns:

        """
        pw1 = self.password.get_secret_value()
        pw2 = self.password2.get_secret_value()

        if pw1 is not None and pw2 is not None and pw1 != pw2:
            raise ValueError("passwords do not match")
        return self


class UserRegistrationScheme(UserEmailScheme, PasswordConfirmSchemeMixin):
    pass


class UserResetPasswordScheme(PasswordSchemeMixin):
    pass
