"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class UsersError(StrEnum):
    SELF_SUSPENSION = "users.self_suspension"


_STATUS: dict[UsersError, int] = {
    UsersError.SELF_SUSPENSION: 409,
}


def users_error(code: UsersError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
