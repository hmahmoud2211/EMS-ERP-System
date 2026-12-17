"""Queries for service orders. Repositories never commit (Rule §11)."""

import uuid

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employee_services.models import ServiceOrder
from app.modules.organizations.interface import Department, departments_in
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


class OrderRepository(RecordRepository[ServiceOrder]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, ServiceOrder, organization_id)

    def _of_departments(self, scope: OrgScope) -> ColumnElement[bool]:
        departments = select(Department.id).where(
            Department.organization_id == self.organization_id, departments_in(scope)
        )
        return ServiceOrder.department_id.in_(departments)

    async def page_in(self, scope: OrgScope, query: ListQuery) -> Page[ServiceOrder]:
        """What the departments in the scope have to do."""
        return await paginate(self.session, self.scoped(self._of_departments(scope)), query)

    async def page_of(self, requester: uuid.UUID, query: ListQuery) -> Page[ServiceOrder]:
        own = self.scoped(ServiceOrder.requester_user_id == requester)
        return await paginate(self.session, own, query)

    async def in_scope(
        self, scope: OrgScope, *conditions: ColumnElement[bool], lock: bool = False
    ) -> ServiceOrder | None:
        return await self.one(self._of_departments(scope), *conditions, lock=lock)
