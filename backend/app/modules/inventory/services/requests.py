"""What somebody asks for and somebody else decides on (SoD-08, PERMISSIONS §8, D-163).

A permission alone isn't enough: nobody decides on their own request, whatever else they may do.
The database refuses it too.
"""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import NegativeStockException, StockAdjustment
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.models.second_person import DecisionStatus
from app.shared.services import second_person

type Request = StockAdjustment | NegativeStockException


def decide(
    request: Request,
    access: AccessContext,
    version: int,
    status: DecisionStatus,
    note: str | None,
) -> None:
    """Approves or rejects it. The caller has it locked."""
    refusal = inventory_error(InventoryError.OWN_REQUEST)
    second_person.decide(
        request, access.principal.user_id, version, status, note, own_request=refusal
    )


def withdraw(request: Request, access: AccessContext, version: int) -> None:
    refusal = inventory_error(InventoryError.NOT_OWN_REQUEST)
    second_person.withdraw(request, access.principal.user_id, version, not_own_request=refusal)


async def people_of(
    session: AsyncSession, requests: Collection[Request]
) -> dict[uuid.UUID, UserSummary]:
    asked = {each.requested_by_id for each in requests}
    decided = {each.decided_by_id for each in requests if each.decided_by_id}
    return await user_summaries(session, asked | decided)


def request_fields(request: Request, people: dict[uuid.UUID, UserSummary]) -> dict[str, Any]:
    decided_by_id = request.decided_by_id
    return {
        "status": DecisionStatus(request.status),
        "requested_by": people.get(request.requested_by_id),
        "decided_by": people.get(decided_by_id) if decided_by_id else None,
        "decided_at": request.decided_at,
        "decision_note": request.decision_note,
        "version": request.version,
        "created_at": request.created_at,
    }
