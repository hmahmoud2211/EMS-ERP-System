"""Database guarantees that hold even if a service check is missed (DATABASE_SCHEMA §3)."""

from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import Index, UniqueConstraint
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.services.branches import BranchService
from app.modules.organizations.services.departments import DepartmentService
from app.modules.organizations.services.organizations import CONSTRAINTS
from app.modules.organizations.services.positions import JobPositionService
from app.modules.organizations.services.teams import TeamService
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from app.shared.models.base import Base

type Build = Callable[[StructureFactories, OrgRecords, OrgRecords], Any]

CROSS_ORGANIZATION_LINKS: dict[str, Build] = {
    "fk_departments_organization_id_branch_id_branches": lambda f, a, b: f.departments.build(
        organization_id=a.organization_id, branch_id=b.branch_id
    ),
    "fk_departments_organization_id_parent_id_departments": lambda f, a, b: f.departments.build(
        organization_id=a.organization_id, parent_id=b.department_id
    ),
    "fk_teams_organization_id_department_id_departments": lambda f, a, b: f.teams.build(
        organization_id=a.organization_id, department_id=b.department_id
    ),
    "fk_job_positions_organization_id_department_id_departments": lambda f, a, b: f.positions.build(
        organization_id=a.organization_id, department_id=b.department_id
    ),
}


async def _insert(session: AsyncSession, record: object) -> None:
    async with session.begin_nested():
        session.add(record)
        await session.flush()


async def _violated_constraint(session: AsyncSession, record: object) -> str:
    with pytest.raises(IntegrityError) as raised:
        await _insert(session, record)
    name: str = raised.value.orig.diag.constraint_name  # type: ignore[union-attr]
    return name


@pytest.mark.parametrize("constraint", CROSS_ORGANIZATION_LINKS)
async def test_composite_keys_reject_links_into_another_organization(
    db_session: AsyncSession,
    factories: StructureFactories,
    org_a: OrgRecords,
    org_b: OrgRecords,
    constraint: str,
) -> None:
    record = CROSS_ORGANIZATION_LINKS[constraint](factories, org_a, org_b)
    assert await _violated_constraint(db_session, record) == constraint


async def test_check_constraints_back_the_service_rules(
    db_session: AsyncSession, factories: StructureFactories, org_a: OrgRecords
) -> None:
    unnamed = factories.teams.build(
        organization_id=org_a.organization_id, department_id=org_a.department_id, name_en=None
    )
    assert await _violated_constraint(db_session, unnamed) == "ck_teams_name_present"

    untitled = factories.positions.build(organization_id=org_a.organization_id, title_en=None)
    assert await _violated_constraint(db_session, untitled) == "ck_job_positions_title_present"

    own_parent = factories.departments.build(organization_id=org_a.organization_id)
    own_parent.parent_id = own_parent.id
    assert await _violated_constraint(db_session, own_parent) == "ck_departments_not_own_parent"

    status = factories.teams.build(
        organization_id=org_a.organization_id, department_id=org_a.department_id, status="gone"
    )
    assert await _violated_constraint(db_session, status) == "ck_teams_status"


def _schema_names() -> set[str]:
    names: set[str] = set()
    for table in Base.metadata.tables.values():
        names |= {str(c.name) for c in table.constraints if c.name}
        names |= {str(index.name) for index in table.indexes if index.name}
    return names


@pytest.mark.parametrize(
    "constraints",
    [
        CONSTRAINTS,
        BranchService.constraints,
        DepartmentService.constraints,
        TeamService.constraints,
        JobPositionService.constraints,
    ],
    ids=["organizations", "branches", "departments", "teams", "job_positions"],
)
def test_every_mapped_constraint_exists(constraints: dict[str, str]) -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(constraints) <= _schema_names()


TENANT_TABLES = sorted(
    name for name, table in Base.metadata.tables.items() if "organization_id" in table.columns
)


def test_the_structure_tables_are_tenant_tables() -> None:
    assert {"branches", "departments", "teams", "job_positions"} <= set(TENANT_TABLES)


@pytest.mark.parametrize("name", TENANT_TABLES)
def test_tenant_tables_are_indexed_by_organization(name: str) -> None:
    """Every query filters by organization first (ARCHITECTURE §8): an index must lead with it."""
    table = Base.metadata.tables[name]
    keys: list[Index | UniqueConstraint] = [*table.indexes]
    keys += [c for c in table.constraints if isinstance(c, UniqueConstraint)]
    leading = {next(iter(key.columns)).name for key in keys}
    assert "organization_id" in leading
    assert any(
        [column.name for column in key.columns] == ["organization_id", "id"] for key in keys
    ), "the target of composite foreign keys"
