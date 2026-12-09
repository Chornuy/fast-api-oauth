from collections.abc import Callable, Coroutine
from typing import Any

from beanie.exceptions import DocumentNotFound
from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError
from pymongo.errors import DuplicateKeyError

from app.core.exception_handler.validations import (
    document_not_found_to_404,
    duplicate_key_to_409,
    request_validation_exception_handler,
)


def root_exception_handlers() -> (
    dict[
        int | type[Exception],
        Callable[[Request, Any], Coroutine[Any, Any, Response]],
    ]
):
    """

    Returns:

    """
    return {
        RequestValidationError: request_validation_exception_handler,
        DocumentNotFound: document_not_found_to_404,
        DuplicateKeyError: duplicate_key_to_409,
    }
