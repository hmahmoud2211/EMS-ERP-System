"""Database guarantees that hold even if a service check is missed (DATABASE_SCHEMA §3)."""

from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.services.branches import BranchService
from app.modules.organizations.services.business_locations import BusinessLocationService
from app.modules.organizations.services.cost_centers import CostCenterService
from app.modules.organizations.services.departments import DepartmentService
from app.modules.organizations.services.organizations import CONSTRAINTS
from app.modules.organizations.services.positions import JobPositionService
from app.modules.organizations.services.teams import TeamService
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from tests.support.constraints import schema_names, violated_constraint

type Build = Callable[[StructureFactories, OrgRecords, OrgRecords], Any]

CROSS_ORGANIZATION_LINKS: dict[str, Build] = {
    "fk_departments_organization_id_branch_id_branches": lambda f, a, b: f.departments.build(
        organization_id=a.organization_id, branch_id=b.branch_id
    ),
    "fk_departments_organization_id_parent_id_departments": lambda f, a, b: f.departments.build(
        organization_id=a.organization_id, parent_id=b.department_id
    ),
    "fk_departments_organization_id_cost_center_id_cost_centers": lambda f, a, b: (
        f.departments.build(organization_id=a.organization_id, cost_center_id=b.cost_center_id)
    ),
    "fk_cost_centers_organization_id_parent_id_cost_centers": lambda f, a, b: f.cost_centers.build(
        organization_id=a.organization_id, parent_id=b.cost_center_id
    ),
    "fk_teams_organization_id_department_id_departments": lambda f, a, b: f.teams.build(
        organization_id=a.organization_id, department_id=b.department_id
    ),
    "fk_job_positions_organization_id_department_id_departments": lambda f, a, b: f.positions.build(
        organization_id=a.organization_id, department_id=b.department_id
    ),
    "fk_business_locations_organization_id_branch_id_branches": lambda f, a, b: f.locations.build(
        organization_id=a.organization_id, branch_id=b.branch_id
    ),
}


@pytest.mark.parametrize("constraint", CROSS_ORGANIZATION_LINKS)
async def test_composite_keys_reject_links_into_another_organization(
    db_session: AsyncSession,
    factories: StructureFactories,
    org_a: OrgRecords,
    org_b: OrgRecords,
    constraint: str,
) -> None:
    record = CROSS_ORGANIZATION_LINKS[constraint](factories, org_a, org_b)
    assert await violated_constraint(db_session, record) == constraint


async def test_check_constraints_back_the_service_rules(
    db_session: AsyncSession, factories: StructureFactories, org_a: OrgRecords
) -> None:
    unnamed = factories.teams.build(
        organization_id=org_a.organization_id, department_id=org_a.department_id, name_en=None
    )
    assert await violated_constraint(db_session, unnamed) == "ck_teams_name_present"

    untitled = factories.positions.build(organization_id=org_a.organization_id, title_en=None)
    assert await violated_constraint(db_session, untitled) == "ck_job_positions_title_present"

    own_parent = factories.departments.build(organization_id=org_a.organization_id)
    own_parent.parent_id = own_parent.id
    assert await violated_constraint(db_session, own_parent) == "ck_departments_not_own_parent"

    own_parent_center = factories.cost_centers.build(organization_id=org_a.organization_id)
    own_parent_center.parent_id = own_parent_center.id
    assert await violated_constraint(db_session, own_parent_center) == (
        "ck_cost_centers_not_own_parent"
    )

    status = factories.teams.build(
        organization_id=org_a.organization_id, department_id=org_a.department_id, status="gone"
    )
    assert await violated_constraint(db_session, status) == "ck_teams_status"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "name_present"),
        ({"latitude": Decimal("90.000001")}, "latitude_range"),
        ({"longitude": Decimal("-180.000001")}, "longitude_range"),
        ({"radius_meters": 19}, "radius_meters_range"),
        ({"radius_meters": 5001}, "radius_meters_range"),
        ({"radius_meters": None}, "position_together"),
        ({"latitude": None, "longitude": None}, "position_together"),
        ({"status": "gone"}, "status"),
    ],
)
async def test_the_position_of_a_location_is_whole_and_on_the_map(
    db_session: AsyncSession,
    factories: StructureFactories,
    org_a: OrgRecords,
    values: dict[str, Any],
    constraint: str,
) -> None:
    location = factories.locations.build(organization_id=org_a.organization_id, **values)
    violated = await violated_constraint(db_session, location)
    assert violated == f"ck_business_locations_{constraint}"


@pytest.mark.parametrize(
    "constraints",
    [
        CONSTRAINTS,
        BranchService.constraints,
        DepartmentService.constraints,
        TeamService.constraints,
        JobPositionService.constraints,
        CostCenterService.constraints,
        BusinessLocationService.constraints,
    ],
    ids=[
        *("organizations", "branches", "departments", "teams", "job_positions", "cost_centers"),
        "business_locations",
    ],
)
def test_every_mapped_constraint_exists(constraints: dict[str, str]) -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(constraints) <= schema_names()
