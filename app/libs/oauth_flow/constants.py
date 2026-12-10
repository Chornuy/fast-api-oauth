from enum import StrEnum


class GrantTypeEnum(StrEnum):
    refresh_token = "refresh_token"
    authorization_code = "authorization_code"
