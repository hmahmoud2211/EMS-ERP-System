"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The projects are a colleague's, so a scope decides whether the caller reaches them.
"""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.projects import permissions
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.tests.support import CATEGORIES, PROJECTS, Delivery
from tests.support.api import Endpoint

ITEM: Final = f"{PROJECTS}/{{id}}"
ACTIONS: Final = f"{ITEM}/actions"
MEMBER: Final = f"{PROJECTS}/{{parent}}/members/{{id}}"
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

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ProjectRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return ProjectRecords(*[uuid.uuid7() for _ in fields(ProjectRecords)])


async def project_records(delivery: Delivery, manager: Person) -> ProjectRecords:
    """A signed contract without a project, types of projects, and the manager's projects as far as
    each action needs, the one in planning with a member."""
    planning_id = await delivery.project(manager)
    return ProjectRecords(
        contract_id=await delivery.signed(manager),
        department_id=delivery.department_id,
        employee_id=(await delivery.person()).employee_id,
        category_id=await delivery.category(),
        unused_id=await delivery.category(),
        inactive_id=await delivery.category(status="inactive"),
        planning_id=planning_id,
        active_id=await delivery.project(manager, ProjectStatus.ACTIVE),
        held_id=await delivery.project(manager, ProjectStatus.ON_HOLD),
        completed_id=await delivery.project(manager, ProjectStatus.COMPLETED),
        member_id=await delivery.member(planning_id, await delivery.person()),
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
ENDPOINTS: Final = (*OF_PROJECTS, *OF_CATEGORIES)
