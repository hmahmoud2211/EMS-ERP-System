"""Synthetic organization structure for tests (Rule §24: no real company or personal data)."""

import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import Branch, Department, JobPosition, Organization, Team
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


class DepartmentFactory(Factory[Department]):
    """Pass `organization_id`, and `parent` for a sub-department; the path is derived from it."""

    model = Department

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"DEP{sequence:03d}",
            "name_en": f"Synthetic Department {sequence}",
            "status": ACTIVE,
        }

    def build(self, **overrides: Any) -> Department:
        parent: Department | None = overrides.pop("parent", None)
        department_id = overrides.pop("id", None) or uuid.uuid7()
        prefix = parent.path if parent is not None else "/"
        if parent is not None:
            overrides |= {"parent_id": parent.id, "organization_id": parent.organization_id}
        return super().build(id=department_id, path=f"{prefix}{department_id}/", **overrides)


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


@dataclass(frozen=True)
class OrgRecords:
    """The ids of one organization's structure. Ids only, so they survive a session rollback."""

    organization_id: uuid.UUID
    branch_id: uuid.UUID
    department_id: uuid.UUID
    team_id: uuid.UUID
    position_id: uuid.UUID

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

    async def organization_with_structure(self, session: AsyncSession) -> OrgRecords:
        """An organization with a branch, a department in it, and a team and a position there."""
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
        records = OrgRecords(organization_id, branch.id, department.id, team.id, position.id)
        await session.commit()
        return records
