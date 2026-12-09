from collections.abc import Sequence
from typing import Any

from beanie.exceptions import DocumentNotFound
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_404_NOT_FOUND, HTTP_409_CONFLICT

VALIDATION_STATUS_MESSAGE = "Request contain errors in data"


class ValidationDetailError(BaseModel):
    field_name: str
    message: str


class DataValidationError(BaseModel):
    success: bool = False
    status_code: int = HTTP_400_BAD_REQUEST
    message: str = VALIDATION_STATUS_MESSAGE
    fields: list[ValidationDetailError] = Field(default=list)


def transform_errors(errors: Sequence[Any]) -> list:
    errors_response = []

    for error in errors:
        error_dict = ValidationDetailError(field_name=".".join(str(v) for v in error["loc"]), message=error["msg"])

        errors_response.append(error_dict)

    return errors_response


async def request_validation_exception_handler(_: Request, exc: DataValidationError) -> JSONResponse:
    """Override default validation exception

    Args:
        _ (Request): request object
        exc (RequestValidationError):

    Returns:

    """
    errors_fields_response = transform_errors(exc.errors())
    error = DataValidationError(fields=errors_fields_response)
    return JSONResponse(
        status_code=HTTP_400_BAD_REQUEST,
        content=error.model_dump(),
    )


async def document_not_found_to_404(_: Request, exec: DocumentNotFound) -> JSONResponse:
    return JSONResponse(status_code=HTTP_404_NOT_FOUND, content={})


async def duplicate_key_to_409(_: Request, exec: DuplicateKeyError) -> JSONResponse:
    return JSONResponse(status_code=HTTP_409_CONFLICT, content={"detail": "Resource already exists"})
