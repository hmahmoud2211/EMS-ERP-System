"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class AuthError(StrEnum):
    # Unknown, expired, already used, or the account can no longer use it: one code for all.
    RESET_TOKEN_INVALID = "auth.reset_token_invalid"  # noqa: S105  # An error code.
    VERIFICATION_TOKEN_INVALID = "auth.verification_token_invalid"  # noqa: S105
    EMAIL_ALREADY_VERIFIED = "auth.email_already_verified"
    # Unknown, expired, used, or out of attempts: sign in again with the password.
    MFA_CHALLENGE_INVALID = "auth.mfa_challenge_invalid"


_STATUS: dict[AuthError, int] = {
    AuthError.RESET_TOKEN_INVALID: 400,
    AuthError.VERIFICATION_TOKEN_INVALID: 400,
    AuthError.EMAIL_ALREADY_VERIFIED: 409,
    AuthError.MFA_CHALLENGE_INVALID: 401,
}


def auth_error(code: AuthError) -> AppError:
    return AppError(code, status_code=_STATUS[code])
