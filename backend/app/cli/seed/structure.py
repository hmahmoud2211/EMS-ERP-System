"""The synthetic organization and its structure, through the `organizations` services."""

from functools import partial

from sqlalchemy import select

from app.cli.seed.data import BRANCHES, DEPARTMENTS, LOCATION, ORGANIZATION, POSITIONS, TEAMS
from app.cli.seed.finance_data import COST_CENTERS, DEPARTMENT_COST_CENTERS
from app.cli.seed.seeding import Seeding
from app.modules.organizations import permissions
from app.modules.organizations.interface import (
    Branch,
    BusinessLocation,
    CostCenter,
    Department,
    JobPosition,
    Organization,
    Team,
)
from app.modules.organizations.schemas.branches import BranchCreate
from app.modules.organizations.schemas.business_locations import BusinessLocationCreate
from app.modules.organizations.schemas.cost_centers import CostCenterCreate
from app.modules.organizations.schemas.departments import DepartmentCreate
from app.modules.organizations.schemas.organizations import OrganizationCreate
from app.modules.organizations.schemas.positions import JobPositionCreate
from app.modules.organizations.schemas.teams import TeamCreate
from app.modules.organizations.services.branches import BranchService
from app.modules.organizations.services.business_locations import BusinessLocationService
from app.modules.organizations.services.cost_centers import CostCenterService
from app.modules.organizations.services.departments import DepartmentService
from app.modules.organizations.services.organizations import OrganizationService
from app.modules.organizations.services.positions import JobPositionService
from app.modules.organizations.services.teams import TeamService


async def seed_structure(seeding: Seeding) -> None:
    await _organization(seeding)
    ids, session = seeding.ids, seeding.session
    branches = BranchService(session, seeding.access(permissions.BRANCHES_MANAGE))
    for code, name_en, name_ar, headquarters in BRANCHES:
        branch = BranchCreate(
            code=code, name_en=name_en, name_ar=name_ar, is_headquarters=headquarters
        )
        await seeding.ensure("branches", code, Branch, partial(branches.create, branch))
    await _cost_centers(seeding)
    departments = DepartmentService(session, seeding.access(permissions.DEPARTMENTS_MANAGE))
    for code, name_en, name_ar, branch_code, parent in DEPARTMENTS:
        department = DepartmentCreate(
            code=code,
            name_en=name_en,
            name_ar=name_ar,
            branch_id=ids[branch_code],
            parent_id=ids[parent] if parent else None,
            cost_center_id=ids[DEPARTMENT_COST_CENTERS[code]],
        )
        add_department = partial(departments.create, department)
        await seeding.ensure("departments", code, Department, add_department)
    teams = TeamService(session, seeding.access(permissions.TEAMS_MANAGE))
    for code, name_en, name_ar, department_code in TEAMS:
        team = TeamCreate(
            code=code, name_en=name_en, name_ar=name_ar, department_id=ids[department_code]
        )
        await seeding.ensure("teams", code, Team, partial(teams.create, team))
    positions = JobPositionService(session, seeding.access(permissions.POSITIONS_MANAGE))
    for code, title_en, title_ar, department_code in POSITIONS:
        position = JobPositionCreate(
            code=code, title_en=title_en, title_ar=title_ar, department_id=ids[department_code]
        )
        add_position = partial(positions.create, position)
        await seeding.ensure("positions", code, JobPosition, add_position)
    locations = BusinessLocationService(session, seeding.access(permissions.LOCATIONS_MANAGE))
    plant = BusinessLocationCreate.model_validate(LOCATION)
    add_plant = partial(locations.create, plant)
    await seeding.ensure("business locations", plant.code, BusinessLocation, add_plant)


async def _cost_centers(seeding: Seeding) -> None:
    access = seeding.access(permissions.COST_CENTERS_MANAGE)
    cost_centers = CostCenterService(seeding.session, access)
    for code, name_en, name_ar, parent in COST_CENTERS:
        cost_center = CostCenterCreate(
            code=code,
            name_en=name_en,
            name_ar=name_ar,
            parent_id=seeding.ids[parent] if parent else None,
        )
        add_cost_center = partial(cost_centers.create, cost_center)
        await seeding.ensure("cost centers", code, CostCenter, add_cost_center)


async def _organization(seeding: Seeding) -> None:
    code = str(ORGANIZATION["code"])
    statement = select(Organization.id).where(Organization.code == code)
    organization_id = (await seeding.session.execute(statement)).scalar_one_or_none()
    if organization_id is None:
        service = OrganizationService(seeding.session, seeding.access(permissions.CREATE))
        payload = OrganizationCreate.model_validate(ORGANIZATION)
        organization = await service.create(payload, seeding.runtime.registry.organization_setups)
        organization_id = organization.id
        seeding.created["organizations"] += 1
    seeding.organization_id = organization_id
