"""Synthetic organization structure for tests (Rule §24: no real company or personal data)."""

import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import (
    Branch,
    BusinessLocation,
    CostCenter,
    Department,
    JobPosition,
    Organization,
    Team,
    TenantStructureRecord,
)
from app.shared.services.tree import path_under
from tests.support.factories import Factory

ACTIVE = RecordStatus.ACTIVE.value


class OrganizationFactory(Factory[Organization]):
    model = Organization

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"SYN{sequence:03d}",
            "legal_name_en": f"Synthetic Company {sequence} (test data)",
            "legal_name_ar": f"شركة تجريبية {sequence}",
            "country_code": "EG",
            "base_currency_code": "EGP",
            "timezone": "Africa/Cairo",
            "default_locale": "en",
            "fiscal_year_start_month": 1,
            "status": ACTIVE,
        }


class BranchFactory(Factory[Branch]):
    """Pass `organization_id`."""

    model = Branch

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"BR{sequence:03d}",
            "name_en": f"Synthetic Branch {sequence}",
            "country_code": "EG",
            "is_headquarters": False,
            "status": ACTIVE,
        }


class TreeFactory[ModelT: TenantStructureRecord](Factory[ModelT]):
    """Pass `organization_id`, or `parent` to place the record under another; the path is derived
    from it."""

    def build(self, **overrides: Any) -> ModelT:
        parent: Any = overrides.pop("parent", None)
        record_id = overrides.pop("id", None) or uuid.uuid7()
        if parent is not None:
            overrides |= {"parent_id": parent.id, "organization_id": parent.organization_id}
        return super().build(id=record_id, path=path_under(parent, record_id), **overrides)


class DepartmentFactory(TreeFactory[Department]):
    model = Department

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"DEP{sequence:03d}",
            "name_en": f"Synthetic Department {sequence}",
            "status": ACTIVE,
        }


class CostCenterFactory(TreeFactory[CostCenter]):
    model = CostCenter

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"CC{sequence:03d}",
            "name_en": f"Synthetic Cost Center {sequence}",
            "status": ACTIVE,
        }


class TeamFactory(Factory[Team]):
    """Pass `organization_id` and `department_id`."""

    model = Team

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"TEAM{sequence:03d}",
            "name_en": f"Synthetic Team {sequence}",
            "status": ACTIVE,
        }


class JobPositionFactory(Factory[JobPosition]):
    """Pass `organization_id`; `department_id` is optional."""

    model = JobPosition

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"POS{sequence:03d}",
            "title_en": f"Synthetic Engineer {sequence}",
            "status": ACTIVE,
        }


class BusinessLocationFactory(Factory[BusinessLocation]):
    """Pass `organization_id`; `branch_id` is optional. The position is synthetic."""

    model = BusinessLocation

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"LOC{sequence:03d}",
            "name_en": f"Synthetic Location {sequence}",
            "latitude": Decimal("30.000000"),
            "longitude": Decimal("31.000000"),
            "radius_meters": 200,
            "status": ACTIVE,
        }


@dataclass(frozen=True)
class OrgRecords:
    """The ids of one organization's structure. Ids only, so they survive a session rollback."""

    organization_id: uuid.UUID
    branch_id: uuid.UUID
    department_id: uuid.UUID
    team_id: uuid.UUID
    position_id: uuid.UUID
    cost_center_id: uuid.UUID
    business_location_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


@dataclass
class StructureFactories:
    organizations: OrganizationFactory = field(default_factory=OrganizationFactory)
    branches: BranchFactory = field(default_factory=BranchFactory)
    departments: DepartmentFactory = field(default_factory=DepartmentFactory)
    teams: TeamFactory = field(default_factory=TeamFactory)
    positions: JobPositionFactory = field(default_factory=JobPositionFactory)
    cost_centers: CostCenterFactory = field(default_factory=CostCenterFactory)
    locations: BusinessLocationFactory = field(default_factory=BusinessLocationFactory)

    async def organization_with_structure(self, session: AsyncSession) -> OrgRecords:
        """An organization with a cost center, a business location of no branch, and a branch with a
        department that has a team and a position. The department names no cost center."""
        organization = await self.organizations.create(session)
        organization_id = organization.id
        branch = await self.branches.create(session, organization_id=organization_id)
        department = await self.departments.create(
            session, organization_id=organization_id, branch_id=branch.id
        )
        team = await self.teams.create(
            session, organization_id=organization_id, department_id=department.id
        )
        position = await self.positions.create(
            session, organization_id=organization_id, department_id=department.id
        )
        cost_center = await self.cost_centers.create(session, organization_id=organization_id)
        location = await self.locations.create(session, organization_id=organization_id)
        records = OrgRecords(
            organization_id,
            branch.id,
            department.id,
            team.id,
            position.id,
            cost_center.id,
            location.id,
        )
        await session.commit()
        return records
