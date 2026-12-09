from typing import TypeVar

from fastapi import Query
from fastapi_pagination.cursor import CursorPage
from fastapi_pagination.customization import (
    CustomizedPage,
    UseExcludedFields,
    UseFieldsAliases,
    UseIncludeTotal,
    UseParamsFields,
)

T = TypeVar("T")

CustomCursorPage = CustomizedPage[
    CursorPage[T],
    UseFieldsAliases(
        items="data",
        current_page_backwards="reverse",
        current_page="current",
        previous_page="previous",
        next_page="next",
    ),
    UseExcludedFields("total", "current_page", "current_page_backwards"),
    UseParamsFields(
        size=Query(10, ge=1, le=100),
    ),
    UseIncludeTotal(False),
]
