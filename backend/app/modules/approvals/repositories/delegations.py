"""Queries for approval delegations. Never commits (Rule §11)."""

import uuid

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.models import ApprovalDelegation
from app.shared.services.query import ListQuery, Page, paginate


class DelegationRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _delegations(self) -> Select[ApprovalDelegation]:
        return select(ApprovalDelegation).where(
            ApprovalDelegation.organization_id == self.organization_id
        )

    async def page(self, involving: uuid.UUID | None, query: ListQuery) -> Page[ApprovalDelegation]:
        """The organization's delegations, or those `involving` a user as delegator or delegate."""
        statement = self._delegations()
        if involving is not None:
            statement = statement.where(
                or_(
                    ApprovalDelegation.delegator_user_id == involving,
                    ApprovalDelegation.delegate_user_id == involving,
                )
            )
        return await paginate(self.session, statement, query)

    async def get(self, delegation_id: uuid.UUID) -> ApprovalDelegation | None:
        statement = self._delegations().where(ApprovalDelegation.id == delegation_id)
        statement = statement.with_for_update().execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    def add(self, delegation: ApprovalDelegation) -> None:
        self.session.add(delegation)
