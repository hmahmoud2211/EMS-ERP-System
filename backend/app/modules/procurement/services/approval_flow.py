"""Sending one of the module's records through the approval engine (D-089): the same for purchase
requests (D-167) and purchase orders (D-169)."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.approvals import interface as approvals
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject, Outcome

# What each outcome does to the record's status.
ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "withdraw",
}

# The record as approvers see it, for a requester and a request type.
type SubjectOf = Callable[[uuid.UUID, uuid.UUID | None], ApprovalSubject]


@dataclass(frozen=True)
class Route:
    requester_user_id: uuid.UUID
    request_type_id: uuid.UUID | None
    # None: it goes back into the approval that returned it.
    workflow_id: uuid.UUID | None


class ApprovalFlow:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: Caller, entity_type: str
    ) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.user_id = caller.principal.user_id
        self.entity_type = entity_type

    async def route(
        self, record_id: uuid.UUID, request_type_id: uuid.UUID | None, *, returned: bool
    ) -> Route:
        """A draft starts an approval. A returned one goes back into its own, under the same
        workflow version and for the same requester."""
        if returned:
            state = await self.state(record_id)
            return Route(state.requester_user_id, state.request_type_id, None)
        chosen = await approvals.chosen_type(
            self.session, self.registry, self.caller, self.entity_type, request_type_id
        )
        if chosen is None:
            raise procurement_error(ProcurementError.APPROVAL_UNAVAILABLE)
        return Route(self.user_id, chosen.id, chosen.workflow_definition_id)

    async def enter(self, route: Route, subject_of: SubjectOf) -> None:
        """With the record in review already: the engine's outcome may move it on at once."""
        subject = subject_of(route.requester_user_id, route.request_type_id)
        await self.session.flush()
        if route.workflow_id is None:
            await approvals.resubmit(self.session, self.registry, subject, self.user_id)
        else:
            await approvals.submit(self.session, self.registry, subject, route.workflow_id)

    async def withdraw(
        self, record_id: uuid.UUID, subject_of: SubjectOf, comment: str | None
    ) -> None:
        state = await self.state(record_id)
        subject = subject_of(state.requester_user_id, state.request_type_id)
        await approvals.cancel(self.session, self.registry, subject, self.user_id, comment)

    async def state(self, record_id: uuid.UUID) -> approvals.ApprovalState:
        state = await approvals.current_approval(
            self.session, self.caller.organization_id, self.entity_type, record_id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return state
