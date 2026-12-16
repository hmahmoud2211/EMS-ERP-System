"""Queries for what employees ask for themselves, of any module (Rule §11: never commits)."""

import uuid

from app.modules.employees.interface import of_employees_in
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


class EmployeeRequestRepository[ModelT](RecordRepository[ModelT]):
    """Of one kind. Its model has an `employee_id`."""

    async def page_in(self, scope: OrgScope, query: ListQuery) -> Page[ModelT]:
        """Those of the employees the scope reaches."""
        statement = self.scoped(of_employees_in(scope, self.model.employee_id))
        return await paginate(self.session, statement, query)

    async def reached(self, scope: OrgScope, request_id: uuid.UUID) -> bool:
        return await self.any(
            self.model.id == request_id, of_employees_in(scope, self.model.employee_id)
        )
