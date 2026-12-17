"""Renders every error as the standard envelope (API_CONVENTIONS §7).

Unexpected exceptions are handled by RequestContextMiddleware: it logs them and returns
internal_error.
"""

import logging
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import (
    AppError,
    ErrorBody,
    ErrorCode,
    ErrorDetail,
    ErrorResponse,
    FieldErrorCode,
)
from app.core.i18n import translate
from app.core.request_context import locale_var, request_id_var
from app.integrations.object_storage import StorageUnavailableError

logger = logging.getLogger("ems.errors")

_PYDANTIC_TO_FIELD_CODE: dict[str, FieldErrorCode] = {
    "missing": FieldErrorCode.REQUIRED,
    "string_too_short": FieldErrorCode.TOO_SHORT,
    "too_short": FieldErrorCode.TOO_SHORT,
    "string_too_long": FieldErrorCode.TOO_LONG,
    "too_long": FieldErrorCode.TOO_LONG,
    "greater_than": FieldErrorCode.OUT_OF_RANGE,
    "greater_than_equal": FieldErrorCode.OUT_OF_RANGE,
    "less_than": FieldErrorCode.OUT_OF_RANGE,
    "less_than_equal": FieldErrorCode.OUT_OF_RANGE,
    "decimal_max_digits": FieldErrorCode.OUT_OF_RANGE,
    "decimal_max_places": FieldErrorCode.OUT_OF_RANGE,
    "decimal_whole_digits": FieldErrorCode.OUT_OF_RANGE,
    "enum": FieldErrorCode.INVALID_CHOICE,
    "literal_error": FieldErrorCode.INVALID_CHOICE,
    "extra_forbidden": FieldErrorCode.UNKNOWN_FIELD,
    # Raised by UpdateSchema when PATCH sends null for a field that cannot be cleared.
    "null_not_allowed": FieldErrorCode.REQUIRED,
}
# Context values that are safe to return as message parameters. The rejected input is never echoed.
_SAFE_PARAMS = {"min_length", "max_length", "gt", "ge", "lt", "le", "max_digits", "decimal_places"}

_HTTP_STATUS_TO_CODE: dict[int, ErrorCode] = {
    400: ErrorCode.MALFORMED_REQUEST,
    401: ErrorCode.AUTHENTICATION_REQUIRED,
    403: ErrorCode.PERMISSION_DENIED,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.METHOD_NOT_ALLOWED,
    409: ErrorCode.CONFLICT,
    413: ErrorCode.PAYLOAD_TOO_LARGE,
    415: ErrorCode.UNSUPPORTED_MEDIA_TYPE,
    429: ErrorCode.RATE_LIMITED,
    503: ErrorCode.SERVICE_UNAVAILABLE,
}


def field_detail(
    field: str,
    code: FieldErrorCode,
    params: dict[str, Any] | None = None,
    *,
    message_key: str | None = None,
) -> ErrorDetail:
    """A localized field problem. `message_key` picks a more specific message than the code's."""
    params = params or {}
    message = translate(message_key or f"fields.{code}", locale_var.get(), params)
    return ErrorDetail(field=field, code=code, message=message, params=params)


def error_response(
    code: str,
    status_code: int,
    details: Sequence[ErrorDetail] = (),
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=translate(f"errors.{code}", locale_var.get()),
            details=list(details),
            request_id=request_id_var.get(),
        )
    )
    return JSONResponse(body.model_dump(mode="json"), status_code=status_code, headers=headers)


def _json_safe(value: Any) -> Any:
    return str(value) if isinstance(value, Decimal) else value


def _validation_details(errors: Sequence[Any], *, within: int = 1) -> list[ErrorDetail]:
    """`within`: how much of each location comes before the field, such as `body`."""
    details = []
    for error in errors:
        location = [str(part) for part in error.get("loc", ())[within:]]
        code = _PYDANTIC_TO_FIELD_CODE.get(error.get("type", ""), FieldErrorCode.INVALID_FORMAT)
        context = error.get("ctx") or {}
        params = {key: _json_safe(value) for key, value in context.items() if key in _SAFE_PARAMS}
        details.append(field_detail(".".join(location) or "body", code, params))
    return details


def schema_details(error: ValidationError) -> list[ErrorDetail]:
    """The field problems of what a service put together itself, such as a row of a file."""
    return _validation_details(error.errors(include_url=False), within=0)


async def _handle_app_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101  # Registered for AppError only.
    return error_response(exc.code, exc.status_code, exc.details, exc.headers)


async def _handle_validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    errors = exc.errors()
    sources = {str(error.get("loc", ("body",))[0]) for error in errors}
    body_unreadable = any(
        error.get("type") == "json_invalid" or tuple(error.get("loc", ())) == ("body",)
        for error in errors
    )
    if body_unreadable:
        return error_response(ErrorCode.MALFORMED_REQUEST, 400)
    if sources == {"body"}:
        return error_response(ErrorCode.VALIDATION_ERROR, 422, _validation_details(errors))
    if sources == {"query"}:
        return error_response(ErrorCode.INVALID_QUERY_PARAMETER, 400, _validation_details(errors))
    # Path and header problems, or a mix of locations, mean the request itself is malformed.
    return error_response(ErrorCode.MALFORMED_REQUEST, 400, _validation_details(errors))


async def _handle_http_exception(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # noqa: S101
    code = _HTTP_STATUS_TO_CODE.get(exc.status_code)
    if code is None:
        code = ErrorCode.INTERNAL_ERROR if exc.status_code >= 500 else ErrorCode.MALFORMED_REQUEST
    return error_response(code, exc.status_code, headers=dict(exc.headers or {}))


async def _handle_stale_data(_: Request, __: Exception) -> JSONResponse:
    """An optimistic-lock UPDATE matched no row: someone else changed the record (D-030)."""
    return error_response(ErrorCode.VERSION_CONFLICT, 409)


async def _handle_storage_outage(_: Request, exc: Exception) -> JSONResponse:
    """Files can't be uploaded or downloaded for now; everything else works (D-092)."""
    logger.error("Object storage failed", extra={"reason": str(exc)})
    return error_response(ErrorCode.SERVICE_UNAVAILABLE, 503)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(StaleDataError, _handle_stale_data)
    app.add_exception_handler(StorageUnavailableError, _handle_storage_outage)
