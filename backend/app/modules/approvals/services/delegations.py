"""Standing delegations (ARCHITECTURE §10, D-089): while one runs, the delegate may act on the
delegator's tasks, on their behalf.

Anyone may delegate their own tasks to someone else in the organization, and revoke it.
`approvals.delegations.manage` also covers other people's delegations, such as for a manager who is
away. A delegation is not passed on: a delegate's own delegate doesn't get the first one's tasks.
One limited to a request type covers only the tasks of that type's requests (D-090).
"""

import uuid
from collections.abc import Collection
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.approvals import permissions
from app.modules.approvals.models import ApprovalDelegation
from app.modules.approvals.repositories.delegations import DelegationRepository
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.schemas.delegations import DelegationCreate, DelegationRead
from app.modules.approvals.schemas.request_types import RequestTypeSummary
from app.modules.approvals.services.routing import Router
from app.modules.users.interface import user_summaries
from app.shared.registries import ModuleRegistry
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found


class DelegationService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        self.session = session
        self.access = access
        self.user_id = access.principal.user_id
        self.repository = DelegationRepository(session, access.organization_id)
        self.requests = RequestRepository(session, access.organization_id)
        self.router = Router(session, registry)
        self.now = datetime.now(UTC)

    async def _manages(self) -> bool:
        return await self.access.grant_for(permissions.DELEGATIONS_MANAGE) is not None

    async def page(self, query: ListQuery) -> Page[ApprovalDelegation]:
        """Every delegation of the organization with the manage permission; otherwise the
        caller's, given or received."""
        involving = None if await self._manages() else self.user_id
        return await self.repository.page(involving, query)

    async def read(self, delegations: Collection[ApprovalDelegation]) -> list[DelegationRead]:
        """With the names of the people and the request type."""
        people = await user_summaries(
            self.session,
            {
                id_
                for each in delegations
                for id_ in (each.delegator_user_id, each.delegate_user_id)
            },
        )
        types = await self.requests.types_by_id(
            {each.request_type_id for each in delegations if each.request_type_id is not None}
        )
        return [
            DelegationRead(
                id=each.id,
                delegator=people.get(each.delegator_user_id),
                delegate=people.get(each.delegate_user_id),
                starts_at=each.starts_at,
                ends_at=each.ends_at,
                revoked_at=each.revoked_at,
                request_type=RequestTypeSummary.model_validate(types[each.request_type_id])
                if each.request_type_id is not None
                else None,
                created_by_id=each.created_by_id,
                created_at=each.created_at,
            )
            for each in delegations
        ]

    async def create(self, payload: DelegationCreate) -> ApprovalDelegation:
        delegator = payload.delegator_user_id or self.user_id
        if delegator != self.user_id and not await self._manages():
            raise AppError(ErrorCode.PERMISSION_DENIED)
        details: list[ErrorDetail] = []
        if payload.ends_at <= max(payload.starts_at, self.now):
            details.append(field_detail("ends_at", FieldErrorCode.OUT_OF_RANGE))
        people = {"delegator_user_id": delegator, "delegate_user_id": payload.delegate_user_id}
        staff = await self.router.staff(self.access.organization_id, people.values())
        for field, person in people.items():
            if person not in staff:
                details.append(field_detail(field, FieldErrorCode.INVALID_REFERENCE))
        type_id = payload.request_type_id
        if type_id is not None and await self.requests.request_type(type_id) is None:
            details.append(field_detail("request_type_id", FieldErrorCode.INVALID_REFERENCE))
        if delegator == payload.delegate_user_id:
            key = "errors.approvals.delegate_self"
            details.append(
                field_detail("delegate_user_id", FieldErrorCode.INVALID_REFERENCE, message_key=key)
            )
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        delegation = ApprovalDelegation(
            organization_id=self.access.organization_id,
            delegator_user_id=delegator,
            delegate_user_id=payload.delegate_user_id,
            starts_at=payload.starts_at,
            ends_at=payload.ends_at,
            request_type_id=type_id,
        )
        self.repository.add(delegation)
        await self.session.commit()
        return delegation

    async def revoke(self, delegation_id: uuid.UUID) -> ApprovalDelegation:
        """Ends a delegation that hasn't ended yet. Others' delegations look missing (`404`)
        without the manage permission."""
        delegation = found(await self.repository.get(delegation_id))
        if delegation.delegator_user_id != self.user_id and not await self._manages():
            raise AppError(ErrorCode.NOT_FOUND)
        if delegation.revoked_at is not None or delegation.ends_at <= self.now:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        delegation.revoked_at = self.now
        await self.session.commit()
        await self.session.refresh(delegation)  # `updated_at` is set by the database.
        return delegation
