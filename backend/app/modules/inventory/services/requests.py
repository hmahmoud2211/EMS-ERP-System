"""What somebody asks for and somebody else decides on (SoD-08, PERMISSIONS §8, D-163).

A permission alone isn't enough: nobody decides on their own request, whatever else they may do.
The database refuses it too.
"""

import uuid
from collections.abc import Collection
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import StockRequestStatus
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import NegativeStockException, StockAdjustment
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.services.versioning import ensure_version

type Request = StockAdjustment | NegativeStockException


def decide(
    request: Request,
    access: AccessContext,
    version: int,
    status: StockRequestStatus,
    note: str | None,
) -> None:
    """Approves or rejects it. The caller has it locked."""
    _still_pending(request, version)
    if request.requested_by_id == access.principal.user_id:
        raise inventory_error(InventoryError.OWN_REQUEST)
    request.status = status
    request.decided_by_id = access.principal.user_id
    request.decided_at = datetime.now(UTC)
    request.decision_note = note


def withdraw(request: Request, access: AccessContext, version: int) -> None:
    _still_pending(request, version)
    if request.requested_by_id != access.principal.user_id:
        raise inventory_error(InventoryError.NOT_OWN_REQUEST)
    request.status = StockRequestStatus.CANCELLED


def _still_pending(request: Request, version: int) -> None:
    ensure_version(request.version, version)
    if request.status != StockRequestStatus.PENDING:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)


async def people_of(
    session: AsyncSession, requests: Collection[Request]
) -> dict[uuid.UUID, UserSummary]:
    asked = {each.requested_by_id for each in requests}
    decided = {each.decided_by_id for each in requests if each.decided_by_id}
    return await user_summaries(session, asked | decided)


def request_fields(request: Request, people: dict[uuid.UUID, UserSummary]) -> dict[str, Any]:
    decided_by_id = request.decided_by_id
    return {
        "status": StockRequestStatus(request.status),
        "requested_by": people.get(request.requested_by_id),
        "decided_by": people.get(decided_by_id) if decided_by_id else None,
        "decided_at": request.decided_at,
        "decision_note": request.decision_note,
        "version": request.version,
        "created_at": request.created_at,
    }
