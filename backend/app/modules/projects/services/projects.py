"""Projects (D-135, D-138, BUSINESS_WORKFLOWS A8): starting one from a signed contract, once, or
without one, changing it until it is over, and deleting one still in planning."""

import uuid
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import FieldErrorCode
from app.modules.contracts.interface import ContractTerms, signed
from app.modules.crm.interface import check_customer
from app.modules.documents.interface import has_documents
from app.modules.organizations.interface import Branch, Department, find_all
from app.modules.projects import permissions
from app.modules.projects.enums import ProjectBudgetStatus, ProjectStatus
from app.modules.projects.events import PROJECT_CREATED, ProjectCreated
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import PROJECT, Project, ProjectBudget, ProjectCategory
from app.modules.projects.schemas.projects import ProjectCreate, ProjectUpdate
from app.modules.projects.services.access import ProjectDesk, check_not_over
from app.modules.projects.services.checks import check_plan, invalid
from app.modules.projects.services.ledger import follow_account, open_account, retire_account
from app.modules.projects.services.managers import check_manager, tell_manager
from app.modules.projects.services.numbers import next_number
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import guarded_write
from app.shared.services.outbox import emit
from app.shared.services.records import ReferenceCheck, apply, merged
from app.shared.services.usage import lock_usage

UNIQUE: Final = {"uq_projects_organization_id_contract_id": "contract_id"}
_PLACE: Final = ("category_id", "department_id", "branch_id")


class ProjectService:
    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id

    async def create(self, payload: ProjectCreate) -> Project:
        desk = self.desk
        contract = await self._contract(payload)
        name = payload.name or (contract.title if contract else None)
        if name is None:
            raise invalid("name", FieldErrorCode.REQUIRED)
        manager = payload.manager_user_id or desk.user_id
        await check_manager(desk, permissions.CREATE, manager)
        place = await self._checked_place(payload.model_dump(include=set(_PLACE)), _PLACE)
        starts_on = payload.starts_on or (contract.starts_on if contract else None)
        due_on = payload.due_on or (contract.ends_on if contract else None)
        check_plan(starts_on, due_on)
        project_id = uuid.uuid7()
        number = await next_number(self.session, self.organization_id)
        account_id = await open_account(
            self.session, self.organization_id, project_id, number, name
        )
        project = Project(
            id=project_id,
            organization_id=self.organization_id,
            number=number,
            name=name,
            description=payload.description,
            contract_id=payload.contract_id,
            customer_id=contract.customer_id if contract else payload.customer_id,
            manager_user_id=manager,
            location=payload.location,
            priority=payload.priority,
            starts_on=starts_on,
            due_on=due_on,
            status=ProjectStatus.PLANNING,
            analytic_account_id=account_id,
            **place,
        )
        async with guarded_write(self.session, UNIQUE):
            self.session.add(project)
        await emit(
            self.session,
            PROJECT_CREATED,
            ProjectCreated(project_id=project.id, contract_id=project.contract_id),
            aggregate_id=project.id,
            organization_id=self.organization_id,
        )
        await tell_manager(desk, project)
        return await self.committed(project)

    async def update(self, project_id: uuid.UUID, payload: ProjectUpdate) -> Project:
        desk = self.desk
        project = await desk.to_change(project_id, permissions.UPDATE, payload.version)
        check_not_over(project)
        changes = {
            name: value
            for name, value in payload.changes().items()
            if value != getattr(project, name)
        }
        check_plan(*merged(project, changes, "starts_on", "due_on").values())
        if changes.keys() & set(_PLACE):
            place = merged(project, changes, *_PLACE)
            changes |= await self._checked_place(place, tuple(changes))
        handed_over = "manager_user_id" in changes
        if handed_over:
            await check_manager(desk, permissions.UPDATE, changes["manager_user_id"])
        apply(project, changes)
        if "name" in changes:
            await follow_account(self.session, project)
        if handed_over:
            await tell_manager(desk, project)
        return await self.committed(project)

    async def delete(self, project_id: uuid.UUID) -> None:
        """One still in planning that keeps no documents and never sent a budget for approval, with
        its members and its plan. Its contract may start another."""
        project = await self.desk.to_change(project_id, permissions.DELETE)
        if not await deletable(self.session, project):
            raise project_error(ProjectError.PROJECT_KEPT)
        await retire_account(self.session, project)
        await self.session.delete(project)
        await self.session.commit()

    async def committed(self, project: Project) -> Project:
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def _contract(self, payload: ProjectCreate) -> ContractTerms | None:
        """What it carries out, which no other project does. Without one it may name a customer."""
        desk = self.desk
        if payload.contract_id is None:
            if payload.customer_id is not None:
                await check_customer(self.session, desk.registry, desk.caller, payload.customer_id)
            return None
        if payload.customer_id is not None:
            raise invalid("customer_id")
        contract = await signed(self.session, desk.registry, desk.caller, payload.contract_id)
        if contract is None:
            raise invalid("contract_id")
        if await desk.projects.any(Project.contract_id == contract.id):
            raise project_error(ProjectError.CONTRACT_HAS_PROJECT)
        return contract

    async def _checked_place(self, place: dict[str, Any], new: tuple[str, ...]) -> dict[str, Any]:
        """Its type, department, and branch, those newly named in use. A department limited to a
        branch says which, unless the request does, and then they agree."""
        await lock_usage(self.session, self.organization_id)
        references = ReferenceCheck()
        categories = RecordRepository(self.session, ProjectCategory, self.organization_id)
        if "category_id" in new:
            references.check("category_id", await categories.get(place["category_id"]))
        departments = await find_all(
            self.session, self.organization_id, Department, [place["department_id"]]
        )
        department = departments.get(place["department_id"])
        if "department_id" in new:
            references.check("department_id", department)
        if "branch_id" in new and place["branch_id"] is not None:
            branches = await find_all(
                self.session, self.organization_id, Branch, [place["branch_id"]]
            )
            references.check("branch_id", branches.get(place["branch_id"]))
        references.raise_if_any()
        limited_to = department.branch_id if department is not None else None
        branch_id = place["branch_id"] or limited_to
        if limited_to is not None and branch_id != limited_to:
            raise invalid("branch_id")
        return place | {"branch_id": branch_id}


async def deletable(session: AsyncSession, project: Project) -> bool:
    if project.status != ProjectStatus.PLANNING:
        return False
    if await RecordRepository(session, ProjectBudget, project.organization_id).any(
        ProjectBudget.project_id == project.id, ProjectBudget.status != ProjectBudgetStatus.DRAFT
    ):
        return False
    return not await has_documents(session, project.organization_id, PROJECT, project.id)
