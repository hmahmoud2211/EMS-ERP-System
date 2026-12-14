"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class UsersError(StrEnum):
    SELF_SUSPENSION = "users.self_suspension"
    MFA_ALREADY_ENABLED = "users.mfa_already_enabled"
    MFA_NOT_ENABLED = "users.mfa_not_enabled"
    MFA_ENROLLMENT_NOT_STARTED = "users.mfa_enrollment_not_started"


_STATUS: dict[UsersError, int] = {
    UsersError.SELF_SUSPENSION: 409,
    UsersError.MFA_ALREADY_ENABLED: 409,
    UsersError.MFA_NOT_ENABLED: 409,
    UsersError.MFA_ENROLLMENT_NOT_STARTED: 409,
}


def users_error(code: UsersError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
