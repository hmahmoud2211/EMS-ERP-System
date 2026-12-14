"""Synthetic roles and role assignments for tests (Rule §24: no real personal data).

The templates and the system role come from the migration (DATABASE_SCHEMA §5). Tests look them up
by code and add custom roles of their own.
"""

import uuid
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.enums import AssignmentScope
from app.modules.access.models import Permission, Role, RoleAssignment, RolePermission
from app.modules.employees.tests.factories import StaffFactories, StaffRecords
from app.modules.users.tests.factories import UserFactory
from app.shared.services.scope import DataScope
from tests.support.factories import Factory


async def template_id(session: AsyncSession, code: str) -> uuid.UUID:
    """The id of a group-wide role: a template or the system role."""
    statement = select(Role.id).where(Role.organization_id.is_(None), Role.code == code)
    return (await session.execute(statement)).scalar_one()


class RoleFactory(Factory[Role]):
    """Pass `organization_id`, or use `custom` with the permissions it grants."""

    model = Role

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "id": uuid.uuid7(),
            "code": f"synthetic_role_{sequence}",
            "name_en": f"Synthetic Role {sequence:03d}",
            "name_ar": f"دور تجريبي {sequence}",
        }

    async def custom(
        self,
        session: AsyncSession,
        organization_id: uuid.UUID | None,
        grants: Mapping[str, DataScope],
        **overrides: Any,
    ) -> Role:
        """A role of the organization granting each permission at its scope. Without an
        organization the role is group-wide, like a template."""
        statement = select(Permission).where(Permission.code.in_(grants))
        found = {p.code: p for p in (await session.execute(statement)).scalars()}
        role = self.build(organization_id=organization_id, **overrides)
        role.permissions = [
            RolePermission(permission_id=found[code].id, data_scope=scope)
            for code, scope in grants.items()
        ]
        session.add(role)
        await session.flush()
        return role


async def assign(
    session: AsyncSession,
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    organization_id: uuid.UUID,
    scope_type: AssignmentScope = AssignmentScope.ORGANIZATION,
    scope_id: uuid.UUID | None = None,
    **overrides: Any,
) -> uuid.UUID:
    """A live assignment of the role to the user, by default over the whole organization."""
    assignment = RoleAssignment(
        id=uuid.uuid7(),
        user_id=user_id,
        role_id=role_id,
        organization_id=organization_id,
        scope_type=scope_type,
        scope_id=scope_id,
        **overrides,
    )
    session.add(assignment)
    await session.flush()
    return assignment.id


@dataclass(frozen=True)
class AccessRecords(StaffRecords):
    """An organization's structure and employee, plus:

    - `role_id`: a custom role that grants `users.view` and was never assigned;
    - `user_id`: an internal account holding another custom role (`assignment_id`).
    """

    role_id: uuid.UUID
    user_id: uuid.UUID
    assignment_id: uuid.UUID


@dataclass
class AccessFactories(StaffFactories):
    users: UserFactory = field(default_factory=UserFactory)
    roles: RoleFactory = field(default_factory=RoleFactory)

    async def organization_with_access(self, session: AsyncSession) -> AccessRecords:
        staff = await self.organization_with_staff(session)
        organization_id = staff.organization_id
        viewing = {"users.view": DataScope.ORGANIZATION}
        role = await self.roles.custom(session, organization_id, viewing)
        held = await self.roles.custom(session, organization_id, viewing)
        user = await self.users.create(session)
        assignment_id = await assign(session, user.id, held.id, organization_id)
        records = AccessRecords(
            **asdict(staff), role_id=role.id, user_id=user.id, assignment_id=assignment_id
        )
        await session.commit()
        return records
