"""The synthetic projects (D-139): the one that carries out the signed contract, under way, with its
team and some of its plan, and internal work without a contract, in planning. Both are the
automation lead's. The engineer plans the first with a role over that project alone."""

import uuid
from datetime import timedelta
from functools import partial
from typing import Final

from sqlalchemy import select

from app.cli.runtime import Operator
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.people import assign_role
from app.cli.seed.seeding import Seeding
from app.modules.access.enums import AssignmentScope
from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.models import Contract
from app.modules.projects import permissions
from app.modules.projects.models import Project, ProjectCategory
from app.modules.projects.schemas.members import ProjectMemberAdd
from app.modules.projects.schemas.milestones import ProjectMilestoneCreate
from app.modules.projects.schemas.projects import ProjectCreate, ProjectOnDay
from app.modules.projects.schemas.tasks import ProjectTaskCreate
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.checks import today
from app.modules.projects.services.lifecycle import ProjectLifecycle
from app.modules.projects.services.members import MemberService
from app.modules.projects.services.milestones import MilestoneService
from app.modules.projects.services.projects import ProjectService
from app.modules.projects.services.task_access import TaskDesk
from app.modules.projects.services.task_lifecycle import TaskLifecycle
from app.modules.projects.services.tasks import TaskService

DELIVERY: Final = "Synthetic power monitoring project"
RESEARCH: Final = "Synthetic remote monitoring research"
_MANAGER: Final = f"automation.lead@{EMAIL_DOMAIN}"
# Whom, by their code, and what they do there.
_TEAM: Final = (
    ("SYN-E004", "Synthetic lead engineer"),
    ("SYN-E008", "Synthetic site technician"),
)


async def seed_projects(seeding: Seeding) -> None:
    for name, create in ((DELIVERY, _delivery), (RESEARCH, _research)):
        await seeding.ensure("projects", name, Project, partial(create, seeding), by="name")
    engineer = seeding.ids[f"automation.engineer@{EMAIL_DOMAIN}"]
    over = (AssignmentScope.PROJECT, seeding.ids[DELIVERY])
    await assign_role(seeding, engineer, "project_engineer", *over)


def _desk(seeding: Seeding) -> ProjectDesk:
    """The manager's, with the authority of the seed."""
    access = Operator(seeding.ids[_MANAGER]).access(seeding.organization_id, permissions.CREATE)
    return ProjectDesk(seeding.session, seeding.runtime.registry, access)


async def _category(seeding: Seeding, code: str) -> uuid.UUID:
    """One of those that every organization starts with."""
    statement = select(ProjectCategory.id).where(
        ProjectCategory.organization_id == seeding.organization_id, ProjectCategory.code == code
    )
    found: uuid.UUID = (await seeding.session.execute(statement)).scalar_one()
    return found


async def _delivery(seeding: Seeding) -> Project:
    desk = _desk(seeding)
    signed = select(Contract.id).where(
        Contract.organization_id == seeding.organization_id,
        Contract.status == ContractStatus.ACTIVE,
    )
    payload = ProjectCreate(
        contract_id=(await seeding.session.execute(signed.limit(1))).scalar_one(),
        category_id=await _category(seeding, "ELECTRICAL"),
        department_id=seeding.ids["SYN-AUT"],
        name=DELIVERY,
        location="Synthetic data hall",
    )
    project_id = (await ProjectService(desk).create(payload)).id
    members = MemberService(desk)
    for code, role in _TEAM:
        member = ProjectMemberAdd(employee_id=seeding.ids[code], role=role)
        await members.add(project_id, member)
    project = await desk.to_read(project_id)
    await ProjectLifecycle(desk).start(project_id, ProjectOnDay(version=project.version))
    await _plan(seeding, desk, project_id)
    return await desk.to_read(project_id)


async def _plan(seeding: Seeding, desk: ProjectDesk, project_id: uuid.UUID) -> None:
    """Three tasks, each after the one before; the first is done."""
    tasks = TaskDesk(desk)
    earlier: list[uuid.UUID] = []
    for title, days in (
        ("Synthetic drawings of the meters", 14),
        ("Synthetic installation of the meters", 56),
        ("Synthetic commissioning of the meters", 112),
    ):
        payload = ProjectTaskCreate(
            title=title,
            assignee_ids=[seeding.ids["SYN-E004"]],
            depends_on_ids=earlier,
            due_on=today() + timedelta(days),
        )
        task = await TaskService(tasks).add(project_id, payload)
        if not earlier:
            moves = TaskLifecycle(tasks)
            task = await moves.start(task.id, ProjectOnDay(version=task.version))
            task = await moves.complete(task.id, ProjectOnDay(version=task.version))
        earlier = [task.id]
    milestone = ProjectMilestoneCreate(
        name="Synthetic handover of the meters", due_on=today() + timedelta(days=120)
    )
    await MilestoneService(desk).add(project_id, milestone)


async def _research(seeding: Seeding) -> Project:
    payload = ProjectCreate(
        name=RESEARCH,
        description="Synthetic internal work: it has no contract and no customer.",
        category_id=await _category(seeding, "IOT"),
        department_id=seeding.ids["SYN-AUT"],
        starts_on=today(),
        due_on=today() + timedelta(days=90),
    )
    return await ProjectService(_desk(seeding)).create(payload)
