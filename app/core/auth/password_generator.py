from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

password_hash = PasswordHash((BcryptHasher(),))


def make_password(password: str) -> str:
    """

    Args:
        password (str):

    Returns:
        str:
    """
    return password_hash.hash(password)


def verify_password(hashed_password: str, plain_password: str) -> bool:
    """

    Args:
        plain_password (str):
        hashed_password (str):

    Returns:
        bool
    """
    return password_hash.verify(plain_password, hashed_password)
