"""Whose profile the signed-in person calls their own (PERMISSIONS §6.2, D-101): the employee
their account is linked to in the active organization, while they are employed there."""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller, Member
from app.core.security import Principal
from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.models import Employee
from app.shared.services.records import found
from app.shared.services.scope import DataScope, OrgScope, Reach


@dataclass(frozen=True, slots=True)
class OwnRecord:
    """Stands in for an `AccessContext` where somebody acts on their own record: it reaches that one
    employee, and needs no permission."""

    principal: Principal
    organization_id: uuid.UUID
    employee_id: uuid.UUID

    @property
    def scope(self) -> OrgScope:
        reach = Reach(employee_ids=frozenset({self.employee_id}))
        return OrgScope(self.organization_id, DataScope.OWN, reach)


async def own_employee_id(session: AsyncSession, member: Caller) -> uuid.UUID | None:
    statement = select(Employee.id).where(
        Employee.organization_id == member.organization_id,
        Employee.user_id == member.principal.user_id,
        Employee.status.in_(CURRENT_STATUSES),
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def own_record(session: AsyncSession, member: Member) -> OwnRecord:
    """`404` for a member who is no employee there, such as an administrator of the group."""
    employee_id = found(await own_employee_id(session, member))
    return OwnRecord(member.principal, member.organization_id, employee_id)
