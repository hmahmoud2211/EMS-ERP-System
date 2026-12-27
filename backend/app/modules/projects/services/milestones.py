"""The milestones of a project, beside what its contract bills (D-136, BUSINESS_WORKFLOWS A10).
Reaching one bills nothing by itself: invoices come with Phase 7."""

import uuid
from collections.abc import Sequence
from typing import Final

from app.modules.contracts.interface import BillingMilestone, billing_milestones, contracts_of
from app.modules.projects import permissions
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import Project, ProjectMilestone
from app.modules.projects.schemas.milestones import (
    ContractPayment,
    ProjectMilestoneCreate,
    ProjectMilestoneRead,
    ProjectMilestones,
    ProjectMilestoneUpdate,
)
from app.modules.projects.schemas.projects import ProjectOnDay
from app.modules.projects.services.access import ProjectDesk, check_not_over
from app.modules.projects.services.checks import day_of, invalid, today
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.money import Money
from app.shared.services.integrity import guarded_write
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version

MAX_MILESTONES: Final = 100
UNIQUE: Final = {
    "uq_project_milestones_organization_id_contract_milestone_id": "contract_milestone_id"
}


class MilestoneService:
    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.milestones = RecordRepository(desk.session, ProjectMilestone, desk.organization_id)

    async def list(self, project_id: uuid.UUID) -> ProjectMilestones:
        return await self._read(await self.desk.to_read(project_id))

    async def add(
        self, project_id: uuid.UUID, payload: ProjectMilestoneCreate
    ) -> ProjectMilestones:
        project = await self._changing(project_id)
        if len(await self._of(project)) >= MAX_MILESTONES:
            raise project_error(ProjectError.PLAN_FULL)
        await self._check_payment(project, payload.contract_milestone_id)
        async with guarded_write(self.session, UNIQUE):
            self.session.add(
                ProjectMilestone(
                    id=uuid.uuid7(),
                    organization_id=self.desk.organization_id,
                    project_id=project.id,
                    **payload.model_dump(),
                )
            )
        return await self._committed(project)

    async def update(
        self, project_id: uuid.UUID, milestone_id: uuid.UUID, payload: ProjectMilestoneUpdate
    ) -> ProjectMilestones:
        project, milestone = await self._pending(project_id, milestone_id, payload.version)
        changes = payload.changes()
        await self._check_payment(project, changes.get("contract_milestone_id"))
        async with guarded_write(self.session, UNIQUE):
            apply(milestone, changes)
        return await self._committed(project)

    async def remove(self, project_id: uuid.UUID, milestone_id: uuid.UUID) -> ProjectMilestones:
        project, milestone = await self._pending(project_id, milestone_id)
        await self.session.delete(milestone)
        return await self._committed(project)

    async def reach(
        self, project_id: uuid.UUID, milestone_id: uuid.UUID, payload: ProjectOnDay
    ) -> ProjectMilestones:
        project, milestone = await self._pending(project_id, milestone_id, payload.version)
        milestone.reached_on = day_of(payload.on)
        return await self._committed(project)

    async def reopen(
        self, project_id: uuid.UUID, milestone_id: uuid.UUID, payload: ActionRequest
    ) -> ProjectMilestones:
        """It wasn't reached after all."""
        project = await self._changing(project_id)
        milestone = await self._one(project, milestone_id, payload.version)
        milestone.reached_on = None
        return await self._committed(project)

    async def _changing(self, project_id: uuid.UUID) -> Project:
        project = await self.desk.to_change(project_id, permissions.TASKS_MANAGE)
        check_not_over(project)
        return project

    async def _pending(
        self, project_id: uuid.UUID, milestone_id: uuid.UUID, version: int | None = None
    ) -> tuple[Project, ProjectMilestone]:
        project = await self._changing(project_id)
        milestone = await self._one(project, milestone_id, version)
        if milestone.reached_on is not None:
            raise project_error(ProjectError.MILESTONE_REACHED)
        return project, milestone

    async def _one(
        self, project: Project, milestone_id: uuid.UUID, version: int | None
    ) -> ProjectMilestone:
        milestone = found(
            await self.milestones.one(
                ProjectMilestone.id == milestone_id, ProjectMilestone.project_id == project.id
            )
        )
        if version is not None:
            ensure_version(milestone.version, version)
        return milestone

    async def _check_payment(self, project: Project, payment_id: uuid.UUID | None) -> None:
        if payment_id is None:
            return
        if payment_id not in {each.id for each, _ in await self._payments(project)}:
            raise invalid("contract_milestone_id")

    async def _payments(self, project: Project) -> Sequence[tuple[BillingMilestone, str]]:
        """What the contract bills, with its currency. Nothing without a contract."""
        organization_id, contract_id = project.organization_id, project.contract_id
        if contract_id is None:
            return []
        contract = (await contracts_of(self.session, organization_id, {contract_id}))[contract_id]
        payments = await billing_milestones(self.session, organization_id, contract_id)
        return [(each, contract.currency_code) for each in payments]

    async def _of(self, project: Project) -> Sequence[ProjectMilestone]:
        return await self.milestones.all(
            ProjectMilestone.project_id == project.id,
            order_by=(ProjectMilestone.due_on, ProjectMilestone.id),
        )

    async def _committed(self, project: Project) -> ProjectMilestones:
        await self.session.commit()
        return await self._read(project)

    async def _read(self, project: Project) -> ProjectMilestones:
        costs = await self.desk.may(permissions.COSTS_VIEW, project.id)
        payments = []
        for each, currency in await self._payments(project):
            amount = {"amount": Money(amount=each.amount, currency=currency)} if costs else {}
            payments.append(
                ContractPayment(id=each.id, title=each.title, due_on=each.due_on, **amount)
            )
        return ProjectMilestones(
            items=[
                ProjectMilestoneRead(
                    id=each.id,
                    name=each.name,
                    due_on=each.due_on,
                    reached_on=each.reached_on,
                    overdue=each.reached_on is None and each.due_on < today(),
                    contract_milestone_id=each.contract_milestone_id,
                    version=each.version,
                )
                for each in await self._of(project)
            ],
            contract_payments=payments,
        )
