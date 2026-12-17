"""Events the leave module records in the outbox (D-087, D-107)."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class LeaveChanged(BaseModel):
    leave_request_id: uuid.UUID
    # Who did it, and so needn't be told.
    by_user_id: uuid.UUID


class BalancesDue(BaseModel):
    # None: everyone's.
    employee_ids: list[uuid.UUID] | None = None


# Approved leave that won't be taken after all. A request that is withdrawn before is the approval
# engine's to tell.
LEAVE_CANCELLED: Final = EventType("leave.request.cancelled", LeaveChanged)
LEAVE_ENTERED: Final = EventType("leave.request.entered", LeaveChanged)
# The rules changed, so the ledger has to follow (`services/following`).
BALANCES_DUE: Final = EventType("leave.balance.due", BalancesDue)

EVENT_TYPES: Final = (LEAVE_CANCELLED, LEAVE_ENTERED, BALANCES_DUE)
