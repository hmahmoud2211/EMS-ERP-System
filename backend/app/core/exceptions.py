"""The error contract (API_CONVENTIONS §7): stable codes, AppError, and the envelope schema.

Services raise AppError with a generic ErrorCode, or with a namespaced module code such as
"finance.unbalanced_entry" plus an explicit status. error_handlers.py renders the envelope.
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ErrorCode(StrEnum):
    MALFORMED_REQUEST = "malformed_request"
    INVALID_QUERY_PARAMETER = "invalid_query_parameter"
    INVALID_CURSOR = "invalid_cursor"
    ORGANIZATION_CONTEXT_REQUIRED = "organization_context_required"
    AUTHENTICATION_REQUIRED = "authentication_required"
    INVALID_CREDENTIALS = "invalid_credentials"
    TOKEN_EXPIRED = "token_expired"  # noqa: S105  # An error code, not a credential.
    TOKEN_INVALID = "token_invalid"  # noqa: S105  # An error code, not a credential.
    ACCOUNT_SUSPENDED = "account_suspended"
    PERMISSION_DENIED = "permission_denied"
    MODULE_DISABLED = "module_disabled"
    REAUTHENTICATION_REQUIRED = "reauthentication_required"
    PASSWORD_CHANGE_REQUIRED = "password_change_required"  # noqa: S105  # An error code.
    MFA_ENROLLMENT_REQUIRED = "mfa_enrollment_required"
    SELF_APPROVAL_FORBIDDEN = "self_approval_forbidden"
    NOT_FOUND = "not_found"
    METHOD_NOT_ALLOWED = "method_not_allowed"
    CONFLICT = "conflict"
    RECORD_IN_USE = "record_in_use"
    DUPLICATE_RECORD = "duplicate_record"
    VERSION_CONFLICT = "version_conflict"
    INVALID_STATE_TRANSITION = "invalid_state_transition"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    REQUEST_IN_PROGRESS = "request_in_progress"
    PERIOD_LOCKED = "period_locked"
    INSUFFICIENT_STOCK = "insufficient_stock"
    PAYLOAD_TOO_LARGE = "payload_too_large"
    UNSUPPORTED_MEDIA_TYPE = "unsupported_media_type"
    VALIDATION_ERROR = "validation_error"
    BUSINESS_RULE_VIOLATION = "business_rule_violation"
    FILE_REJECTED = "file_rejected"
    CLIENT_UPGRADE_REQUIRED = "client_upgrade_required"
    RATE_LIMITED = "rate_limited"
    INTERNAL_ERROR = "internal_error"
    SERVICE_UNAVAILABLE = "service_unavailable"


_FORBIDDEN_CODES = (
    ErrorCode.ACCOUNT_SUSPENDED,
    ErrorCode.PERMISSION_DENIED,
    ErrorCode.MODULE_DISABLED,
    ErrorCode.REAUTHENTICATION_REQUIRED,
    ErrorCode.PASSWORD_CHANGE_REQUIRED,
    ErrorCode.MFA_ENROLLMENT_REQUIRED,
    ErrorCode.SELF_APPROVAL_FORBIDDEN,
)
_CONFLICT_CODES = (
    ErrorCode.CONFLICT,
    ErrorCode.RECORD_IN_USE,
    ErrorCode.DUPLICATE_RECORD,
    ErrorCode.VERSION_CONFLICT,
    ErrorCode.INVALID_STATE_TRANSITION,
    ErrorCode.IDEMPOTENCY_CONFLICT,
    ErrorCode.REQUEST_IN_PROGRESS,
    ErrorCode.PERIOD_LOCKED,
    ErrorCode.INSUFFICIENT_STOCK,
)

# The HTTP status of every generic code, as listed in API_CONVENTIONS §7.
ERROR_STATUS: dict[ErrorCode, int] = {
    ErrorCode.MALFORMED_REQUEST: 400,
    ErrorCode.INVALID_QUERY_PARAMETER: 400,
    ErrorCode.INVALID_CURSOR: 400,
    ErrorCode.ORGANIZATION_CONTEXT_REQUIRED: 400,
    ErrorCode.AUTHENTICATION_REQUIRED: 401,
    ErrorCode.INVALID_CREDENTIALS: 401,
    ErrorCode.TOKEN_EXPIRED: 401,
    ErrorCode.TOKEN_INVALID: 401,
    **dict.fromkeys(_FORBIDDEN_CODES, 403),
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.METHOD_NOT_ALLOWED: 405,
    **dict.fromkeys(_CONFLICT_CODES, 409),
    ErrorCode.PAYLOAD_TOO_LARGE: 413,
    ErrorCode.UNSUPPORTED_MEDIA_TYPE: 415,
    ErrorCode.VALIDATION_ERROR: 422,
    ErrorCode.BUSINESS_RULE_VIOLATION: 422,
    ErrorCode.FILE_REJECTED: 422,
    ErrorCode.CLIENT_UPGRADE_REQUIRED: 426,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.INTERNAL_ERROR: 500,
    ErrorCode.SERVICE_UNAVAILABLE: 503,
}


class FieldErrorCode(StrEnum):
    REQUIRED = "required"
    INVALID_FORMAT = "invalid_format"
    TOO_SHORT = "too_short"
    TOO_LONG = "too_long"
    OUT_OF_RANGE = "out_of_range"
    INVALID_CHOICE = "invalid_choice"
    NOT_UNIQUE = "not_unique"
    INVALID_REFERENCE = "invalid_reference"
    INACTIVE_REFERENCE = "inactive_reference"
    UNKNOWN_FIELD = "unknown_field"
    # The value doesn't match what is stored, such as the current password (D-063).
    INCORRECT = "incorrect"
    # A new password that was used recently (SECURITY §3.1).
    PASSWORD_REUSED = "password_reused"  # noqa: S105  # A field error code, not a credential.
    # A common password, a simple pattern, or one built from the account's own details.
    TOO_COMMON = "too_common"
    # A new password without a kind of character the policy requires (D-074).
    MISSING_CHARACTERS = "missing_characters"


class ErrorDetail(BaseModel):
    field: str = Field(description="Dotted path to the field, e.g. lines.2.quantity")
    code: FieldErrorCode
    message: str
    params: dict[str, Any] = Field(default_factory=dict)


class ErrorBody(BaseModel):
    code: str = Field(description="Stable machine code. Clients map it to errors.<code>.")
    message: str = Field(description="Localized from Accept-Language. For display and logs only.")
    details: list[ErrorDetail] = Field(default_factory=list)
    request_id: str | None


class ErrorResponse(BaseModel):
    error: ErrorBody


class AppError(Exception):
    """An expected failure that maps to the error envelope. Never carries internal details."""

    def __init__(
        self,
        code: ErrorCode | str,
        *,
        status_code: int | None = None,
        details: list[ErrorDetail] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        if status_code is None:
            if not isinstance(code, ErrorCode):
                msg = f"Module error code {code!r} needs an explicit status_code"
                raise TypeError(msg)
            status_code = ERROR_STATUS[code]
        super().__init__(str(code))
        self.code = str(code)
        self.status_code = status_code
        self.details = details or []
        self.headers = headers or {}


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI `responses` entries that document the shared ErrorResponse schema."""
    return {status: {"model": ErrorResponse} for status in status_codes}
