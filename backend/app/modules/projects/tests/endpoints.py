"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The projects are a colleague's, so a scope decides whether the caller reaches them.
"""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.projects import permissions
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.tests.support import BUDGETS, CATEGORIES, PROJECTS, TASKS, Delivery, today
from tests.support.api import MEMBER as MEMBERSHIP
from tests.support.api import Endpoint

ITEM: Final = f"{PROJECTS}/{{id}}"
ACTIONS: Final = f"{ITEM}/actions"
MEMBER: Final = f"{PROJECTS}/{{parent}}/members/{{id}}"
ELEMENT: Final = f"{PROJECTS}/{{parent}}/wbs/{{id}}"
MILESTONE: Final = f"{PROJECTS}/{{parent}}/milestones/{{id}}"
TASK: Final = f"{TASKS}/{{id}}"
BUDGET: Final = f"{BUDGETS}/{{id}}"
# Withdrawn only from an approval in progress, which a budget made directly doesn't have.
NEEDS_AN_APPROVAL: Final = f"{BUDGET}/actions/withdraw"
CATEGORY: Final = f"{CATEGORIES}/{{id}}"


@dataclass(frozen=True)
class ProjectRecords:
    contract_id: uuid.UUID
    department_id: uuid.UUID
    employee_id: uuid.UUID
    category_id: uuid.UUID
    unused_id: uuid.UUID
    inactive_id: uuid.UUID
    planning_id: uuid.UUID
    active_id: uuid.UUID
    held_id: uuid.UUID
    completed_id: uuid.UUID
    member_id: uuid.UUID
    element_id: uuid.UUID
    milestone_id: uuid.UUID
    reached_id: uuid.UUID
    todo_id: uuid.UUID
    doing_id: uuid.UUID
    blocked_id: uuid.UUID
    done_id: uuid.UUID
    draft_id: uuid.UUID
    returned_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ProjectRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return ProjectRecords(*[uuid.uuid7() for _ in fields(ProjectRecords)])


async def project_records(delivery: Delivery, manager: Person) -> ProjectRecords:
    """A signed contract without a project, types of projects, and the manager's projects as far as
    each action needs: the one in planning with a member and a plan, the active one with tasks
    and a budget."""
    planning_id = await delivery.project(manager)
    active_id = await delivery.project(manager, ProjectStatus.ACTIVE)
    held_id = await delivery.project(manager, ProjectStatus.ON_HOLD)
    await delivery.budgets_approved_by(await delivery.person())
    return ProjectRecords(
        contract_id=await delivery.signed(manager),
        department_id=delivery.department_id,
        employee_id=(await delivery.person()).employee_id,
        category_id=await delivery.category(),
        unused_id=await delivery.category(),
        inactive_id=await delivery.category(status="inactive"),
        planning_id=planning_id,
        active_id=active_id,
        held_id=held_id,
        completed_id=await delivery.project(manager, ProjectStatus.COMPLETED),
        member_id=await delivery.member(planning_id, await delivery.person()),
        element_id=await delivery.element(planning_id),
        milestone_id=await delivery.milestone(planning_id),
        reached_id=await delivery.milestone(planning_id, reached_on=today()),
        todo_id=await delivery.task(active_id),
        doing_id=await delivery.task(active_id, "in_progress"),
        blocked_id=await delivery.task(active_id, "blocked"),
        done_id=await delivery.task(active_id, "done"),
        draft_id=await delivery.budget(active_id),
        returned_id=await delivery.budget(held_id, "returned"),
    )


type ProjectEndpoint = Endpoint[ProjectRecords]


def _version(_: ProjectRecords) -> dict[str, Any]:
    return {"version": 1}


def _reason(_: ProjectRecords) -> dict[str, Any]:
    return {"version": 1, "reason": "Synthetic reason"}


def _started(records: ProjectRecords) -> dict[str, Any]:
    names = ("contract_id", "category_id", "department_id")
    return {name: str(getattr(records, name)) for name in names}


_VIEW, _UPDATE = permissions.VIEW, permissions.UPDATE
_MEMBERS, _CATEGORIES = permissions.MEMBERS_MANAGE, permissions.CATEGORIES_MANAGE
OF_PROJECTS: Final[tuple[ProjectEndpoint, ...]] = (
    Endpoint("GET", PROJECTS, _VIEW, "planning"),
    Endpoint("POST", PROJECTS, permissions.CREATE, "planning", _started),
    Endpoint("GET", ITEM, _VIEW, "planning"),
    Endpoint("PATCH", ITEM, _UPDATE, "planning", lambda _: {"version": 1, "name": "Renamed"}),
    Endpoint("DELETE", ITEM, permissions.DELETE, "planning"),
    Endpoint("POST", f"{ACTIONS}/start", _UPDATE, "planning", _version),
    Endpoint("POST", f"{ACTIONS}/hold", _UPDATE, "active", _reason),
    Endpoint("POST", f"{ACTIONS}/resume", _UPDATE, "held", _version),
    Endpoint("POST", f"{ACTIONS}/complete", _UPDATE, "active", _version),
    Endpoint("POST", f"{ACTIONS}/close", _UPDATE, "completed", _version),
    Endpoint("POST", f"{ACTIONS}/cancel", _UPDATE, "active", _reason),
    Endpoint("GET", f"{ITEM}/members", _VIEW, "planning"),
    Endpoint(
        "POST",
        f"{ITEM}/members",
        _MEMBERS,
        "planning",
        lambda records: {"employee_id": str(records.employee_id)},
    ),
    Endpoint(
        "PATCH",
        MEMBER,
        _MEMBERS,
        "member",
        lambda _: {"version": 1, "role": "Synthetic site lead"},
        parent="planning",
    ),
    Endpoint("DELETE", MEMBER, _MEMBERS, "member", parent="planning"),
)
_PLAN = permissions.TASKS_MANAGE
OF_PLAN: Final[tuple[ProjectEndpoint, ...]] = (
    Endpoint("GET", f"{ITEM}/wbs", _VIEW, "planning"),
    Endpoint("POST", f"{ITEM}/wbs", _PLAN, "planning", lambda _: {"name": "Synthetic wiring"}),
    Endpoint(
        "PATCH",
        ELEMENT,
        _PLAN,
        "element",
        lambda _: {"version": 1, "name": "Renamed"},
        parent="planning",
    ),
    Endpoint("DELETE", ELEMENT, _PLAN, "element", parent="planning"),
    Endpoint("GET", TASKS, _VIEW, "todo"),
    Endpoint("GET", f"{TASKS}/mine", _VIEW, "todo"),
    Endpoint("POST", f"{ITEM}/tasks", _PLAN, "planning", lambda _: {"title": "Synthetic wiring"}),
    Endpoint("GET", TASK, _VIEW, "todo"),
    Endpoint("PATCH", TASK, _PLAN, "todo", lambda _: {"version": 1, "title": "Renamed"}),
    Endpoint("DELETE", TASK, _PLAN, "todo"),
    Endpoint("POST", f"{TASK}/actions/cancel", _PLAN, "todo", _reason),
    Endpoint("GET", f"{ITEM}/milestones", _VIEW, "planning"),
    Endpoint(
        "POST",
        f"{ITEM}/milestones",
        _PLAN,
        "planning",
        lambda _: {"name": "Synthetic delivery", "due_on": "2030-01-31"},
    ),
    Endpoint(
        "PATCH",
        MILESTONE,
        _PLAN,
        "milestone",
        lambda _: {"version": 1, "name": "Renamed"},
        parent="planning",
    ),
    Endpoint("DELETE", MILESTONE, _PLAN, "milestone", parent="planning"),
    Endpoint("POST", f"{MILESTONE}/actions/reach", _PLAN, "milestone", _version, parent="planning"),
    Endpoint("POST", f"{MILESTONE}/actions/reopen", _PLAN, "reached", _version, parent="planning"),
)
# Open to whoever sees the project, and then only for whoever the task is given to or plans it.
OF_WORK: Final[tuple[ProjectEndpoint, ...]] = (
    Endpoint("POST", f"{TASK}/actions/start", _VIEW, "todo", _version),
    Endpoint("POST", f"{TASK}/actions/block", _VIEW, "doing", _reason),
    Endpoint("POST", f"{TASK}/actions/unblock", _VIEW, "blocked", _version),
    Endpoint("POST", f"{TASK}/actions/complete", _VIEW, "doing", _version),
    Endpoint("POST", f"{TASK}/actions/reopen", _VIEW, "done", _version),
)
_BUDGET = permissions.BUDGETS_MANAGE
_LINES: Final = [{"cost_type": "material", "amount": "250.00"}]
OF_BUDGETS: Final[tuple[ProjectEndpoint, ...]] = (
    Endpoint("GET", f"{ITEM}/budget", permissions.BUDGETS_VIEW, "active"),
    Endpoint("GET", f"{ITEM}/budgets", permissions.BUDGETS_VIEW, "active"),
    Endpoint("POST", f"{ITEM}/budgets", _BUDGET, "planning", lambda _: {"lines": _LINES}),
    # Its approvers read one too: its own rules decide.
    Endpoint("GET", BUDGET, MEMBERSHIP, "draft"),
    Endpoint("PATCH", BUDGET, _BUDGET, "draft", lambda _: {"version": 1, "lines": _LINES}),
    Endpoint("DELETE", BUDGET, _BUDGET, "draft"),
    Endpoint("POST", f"{BUDGET}/actions/submit", _BUDGET, "draft", _version),
    Endpoint("POST", f"{BUDGET}/actions/withdraw", _BUDGET, "returned", _version),
)
OF_CATEGORIES: Final[tuple[ProjectEndpoint, ...]] = (
    Endpoint("GET", CATEGORIES, _VIEW, "category"),
    Endpoint(
        "POST",
        CATEGORIES,
        _CATEGORIES,
        "category",
        lambda _: {"code": "SYN-NEW", "name_en": "Synthetic new type"},
    ),
    Endpoint("GET", CATEGORY, _VIEW, "category"),
    Endpoint(
        "PATCH", CATEGORY, _CATEGORIES, "category", lambda _: {"version": 1, "name_en": "Renamed"}
    ),
    Endpoint("DELETE", CATEGORY, _CATEGORIES, "unused"),
    Endpoint("POST", f"{CATEGORY}/actions/activate", _CATEGORIES, "inactive", _version),
    Endpoint("POST", f"{CATEGORY}/actions/deactivate", _CATEGORIES, "category", _version),
)
ENDPOINTS: Final = (*OF_PROJECTS, *OF_PLAN, *OF_WORK, *OF_BUDGETS, *OF_CATEGORIES)
