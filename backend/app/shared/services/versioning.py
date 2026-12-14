"""Optimistic locking (D-030, API_CONVENTIONS §9): the client sends the version it last read."""

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode


def ensure_version(current: int, expected: int) -> None:
    """Raises `409 version_conflict`, with the current version in the details, on a mismatch.

    A concurrent write between this check and the UPDATE is still caught by `version_id_col`.
    """
    if current != expected:
        detail = field_detail(
            "version",
            FieldErrorCode.OUT_OF_RANGE,
            {"current_version": current},
            message_key="fields.current_version",
        )
        raise AppError(ErrorCode.VERSION_CONFLICT, details=[detail])
