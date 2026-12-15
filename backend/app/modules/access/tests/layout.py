"""A layout of placements and accounts in organization A, shared by the resolver and effective
access tests (PERMISSIONS §1, §3). Every record is synthetic."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.organizations.interface import Department


@dataclass(frozen=True)
class Layout:
    """Organization A. Its first branch holds department D (`e1`) and D's sub-department S, where
    `me` works with `e_sub`. A second branch holds department D2, with `e2` and `report`, who
    reports to `me`. `user_id` is `me`'s account; `stranger_id` is an account with no employee."""

    records: AccessRecords
    sub_id: uuid.UUID
    branch2_id: uuid.UUID
    department2_id: uuid.UUID
    me: uuid.UUID
    e_sub: uuid.UUID
    e2: uuid.UUID
    report: uuid.UUID
    user_id: uuid.UUID
    stranger_id: uuid.UUID

    @property
    def organization_id(self) -> uuid.UUID:
        return self.records.organization_id

    @property
    def everyone(self) -> set[uuid.UUID]:
        return {self.records.employee_id, self.me, self.e_sub, self.e2, self.report}


async def build_layout(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords
) -> Layout:
    organization_id, branch_id = org_a.organization_id, org_a.branch_id
    employees, users = factories.employees, factories.users
    parent = await db_session.get(Department, org_a.department_id)
    sub = await factories.departments.create(db_session, parent=parent, branch_id=branch_id)
    branch2 = await factories.branches.create(db_session, organization_id=organization_id)
    department2 = await factories.departments.create(
        db_session, organization_id=organization_id, branch_id=branch2.id
    )
    user, stranger = await users.create(db_session), await users.create(db_session)
    at_sub = {"organization_id": organization_id, "branch_id": branch_id, "department_id": sub.id}
    at_d2 = {
        "organization_id": organization_id,
        "branch_id": branch2.id,
        "department_id": department2.id,
    }
    me = await employees.create(db_session, user_id=user.id, **at_sub)
    e_sub = await employees.create(db_session, **at_sub)
    e2 = await employees.create(db_session, **at_d2)
    report = await employees.create(db_session, manager_employee_id=me.id, **at_d2)
    layout = Layout(
        org_a,
        sub.id,
        branch2.id,
        department2.id,
        me.id,
        e_sub.id,
        e2.id,
        report.id,
        user.id,
        stranger.id,
    )
    await db_session.commit()
    return layout
