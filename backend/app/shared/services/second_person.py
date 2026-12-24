"""Decides on what somebody else asked for (`app.shared.models.second_person`).

A permission alone isn't enough: nobody decides on their own request, whatever else they may do. A
module passes the error that says so in its own words.
"""

import uuid
from datetime import UTC, datetime

from app.core.exceptions import AppError, ErrorCode
from app.shared.models.second_person import DecidedMixin, DecisionStatus
from app.shared.services.versioning import ensure_version


def decide(
    request: DecidedMixin,
    user_id: uuid.UUID,
    version: int,
    status: DecisionStatus,
    note: str | None,
    *,
    own_request: AppError,
) -> None:
    """Approves or rejects it. The caller has it locked."""
    _still_pending(request, version)
    if request.requested_by_id == user_id:
        raise own_request
    request.status = status
    request.decided_by_id = user_id
    request.decided_at = datetime.now(UTC)
    request.decision_note = note


def withdraw(
    request: DecidedMixin, user_id: uuid.UUID, version: int, *, not_own_request: AppError
) -> None:
    _still_pending(request, version)
    if request.requested_by_id != user_id:
        raise not_own_request
    request.status = DecisionStatus.CANCELLED


def _still_pending(request: DecidedMixin, version: int) -> None:
    ensure_version(request.version, version)
    if request.status != DecisionStatus.PENDING:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
