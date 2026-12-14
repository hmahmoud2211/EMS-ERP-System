"""Allowlisted values of sessions and the login history (DATABASE_SCHEMA §4)."""

from enum import StrEnum


class ClientPlatform(StrEnum):
    """From the `X-Client-Platform` header (API_CONVENTIONS §1)."""

    IOS = "ios"
    ANDROID = "android"


class LoginEventType(StrEnum):
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    TOKEN_REUSE = "token_reuse"  # noqa: S105  # An event type, not a credential.
    LOCKED = "locked"
    PASSWORD_RESET_REQUESTED = "password_reset_requested"  # noqa: S105
    PASSWORD_RESET = "password_reset"  # noqa: S105
    MFA_REQUIRED = "mfa_required"
    MFA_FAILURE = "mfa_failure"
