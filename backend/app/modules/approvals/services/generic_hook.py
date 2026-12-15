"""How `approvals` registers its own approvable record, the generic request (D-090).

Its conditions may test `request_type`, the request type's code, so one workflow can route several
types differently, besides the built-in facts: the amount (from the form's amount field) and the
requester's branch and department. Its number comes from the `approvals.generic_request` sequence.
"""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import REQUEST
from app.modules.approvals.models import GENERIC_REQUEST, GenericRequest
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    Fact,
    FactKind,
    Outcome,
)
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

REQUEST_TYPE_FACT: Final = "request_type"
REQUEST_NUMBERS: Final = DocumentType(
    GENERIC_REQUEST, NumberFormat("REQ-{YYYY}-", 5, ResetPolicy.YEARLY)
)
_ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "cancel",
}


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the request to its approval's outcome. Submitting already moved it to `in_review`:
    the request's own service does that before it numbers and submits it."""
    action = _ACTIONS.get(outcome.outcome)
    if action is None:
        return
    record = await session.get_one(GenericRequest, outcome.entity_id)
    record.status = REQUEST.target(action, record.status)


GENERIC_REQUEST_TYPE: Final = ApprovableType(
    GENERIC_REQUEST,
    hook=apply_outcome,
    facts=(Fact(REQUEST_TYPE_FACT, FactKind.STRING),),
    link="/requests/{id}",
)
