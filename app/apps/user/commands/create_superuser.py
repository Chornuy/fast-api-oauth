import asyncclick as click

from app.apps.registration.api.schemas import PasswordSchemeMixin, UserEmailScheme
from app.apps.user.models import User
from app.libs.managment import get_fast_api_cli

fast_api_cli = get_fast_api_cli()


class SuperUserModel(UserEmailScheme, PasswordSchemeMixin):
    pass


@fast_api_cli.command()
async def create_superuser():
    superuser_email = await click.prompt("Please enter an email", type=str)
    superuser_password = await click.prompt("Please enter a password", type=str)

    super_user_model = SuperUserModel(email=superuser_email, password1=superuser_password)

    user = await User.repository.ger_user_by_email(super_user_model.email)
    if user:
        click.confirm("User with this email exist, recreate user?", abort=True)
        user.password = User.make_password(str(super_user_model.password))
    else:
        user = await User.repository.create_superuser(
            email=super_user_model.email, password=str(super_user_model.password)
        )

    await user.save()
