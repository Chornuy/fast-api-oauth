from enum import StrEnum


class TokenType(StrEnum):
    refresh_token = "refresh_token"
    access_token = "access_token"

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value in cls._value2member_map_
