"""Every endpoint of the module, with the permission it needs and a valid request for it (D-057).

The records are one organization's: a published workflow, another workflow's draft with a step, a
request in review whose task is the approver's, and the approver's delegation to a colleague. For
generic requests (D-090): a published form, another form's draft, a request type, and two of the
approver's own requests, a draft and one in review.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import (
    GENERIC_REQUEST,
    ApprovalDelegation,
    WorkflowStep,
    WorkflowVersion,
)
from app.modules.approvals.tests.requests import (
    VALUES,
    draft_request,
    form_schema,
    form_version,
    request_type,
    submitted_request,
)
from app.modules.approvals.tests.support import (
    TEST_TYPE,
    Person,
    Review,
    Staff,
    published_workflow,
    subject,
    user_step,
)
from app.shared.registries import ModuleRegistry
from tests.support.api import MEMBER, Endpoint


@dataclass(frozen=True)
class ApprovalRecords:
    organization_id: uuid.UUID
    approver: Person
    colleague: Person
    workflow_id: uuid.UUID
    version_id: uuid.UUID
    instance_id: uuid.UUID
    task_id: uuid.UUID
    delegation_id: uuid.UUID
    generic_workflow_id: uuid.UUID
    form_id: uuid.UUID
    form_version_id: uuid.UUID
    request_type_id: uuid.UUID
    request_id: uuid.UUID
    pending_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ApprovalRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    person = Person(uuid.uuid7(), uuid.uuid7())
    return ApprovalRecords(uuid.uuid7(), person, person, *(uuid.uuid7() for _ in range(11)))


async def approval_records(
    session: AsyncSession, factories: AccessFactories, org: AccessRecords, registry: ModuleRegistry
) -> ApprovalRecords:
    staff = Staff(session, factories, org)
    organization_id = org.organization_id
    requester, approver, colleague = [await staff.person() for _ in range(3)]
    workflow_id = await published_workflow(session, organization_id, [user_step(1, approver)])
    drafted = await published_workflow(session, organization_id, [user_step(1, approver)])
    draft = WorkflowVersion(
        id=uuid.uuid7(),
        organization_id=organization_id,
        workflow_definition_id=drafted,
        version_no=2,
        status=VersionStatus.DRAFT,
    )
    session.add(draft)
    await session.flush()
    session.add(
        WorkflowStep(
            organization_id=organization_id, workflow_version_id=draft.id, **user_step(1, colleague)
        )
    )
    review = Review(session, registry, organization_id)
    instance = await review.submit(subject(organization_id, requester), workflow_id)
    (task,) = (await review.pending(instance)).values()
    now = datetime.now(UTC)
    delegation = ApprovalDelegation(
        id=uuid.uuid7(),
        organization_id=organization_id,
        delegator_user_id=approver.user_id,
        delegate_user_id=colleague.user_id,
        starts_at=now + timedelta(days=1),
        ends_at=now + timedelta(days=8),
    )
    session.add(delegation)
    generic_workflow_id = await published_workflow(
        session,
        organization_id,
        [user_step(1, colleague)],
        entity_type=GENERIC_REQUEST,
        cancellable_in_review=True,
    )
    form = await form_version(session, organization_id)
    drafted_form = await form_version(session, organization_id, status=VersionStatus.DRAFT)
    kind = await request_type(
        session, organization_id, generic_workflow_id, form.form_definition_id
    )
    own = await draft_request(session, kind, form, approver)
    pending = await submitted_request(session, registry, kind, form, approver)
    await session.commit()
    return ApprovalRecords(
        organization_id,
        approver,
        colleague,
        workflow_id,
        draft.id,
        instance.id,
        task.id,
        delegation.id,
        generic_workflow_id,
        form.form_definition_id,
        drafted_form.id,
        kind.id,
        own.id,
        pending.id,
    )


type ApprovalEndpoint = Endpoint[ApprovalRecords]
type Body = Callable[[ApprovalRecords], dict[str, Any]]

_REASON: Body = lambda _: {"comment": "Synthetic reason"}  # noqa: E731
_TO_COLLEAGUE: Body = lambda records: {"user_id": str(records.colleague.user_id)}  # noqa: E731


def _workflow(_: ApprovalRecords) -> dict[str, Any]:
    return {"code": _code(), "name_en": "Synthetic workflow", "entity_type": TEST_TYPE}


def _code() -> str:
    return f"synthetic_{uuid.uuid7().hex[-10:]}"


def _form(_: ApprovalRecords) -> dict[str, Any]:
    return {"code": _code(), "name_en": "Synthetic form"}


def _request_type(records: ApprovalRecords) -> dict[str, Any]:
    return {
        "code": _code(),
        "name_en": "Synthetic request type",
        "form_definition_id": str(records.form_id),
        "workflow_definition_id": str(records.generic_workflow_id),
    }


def _request(records: ApprovalRecords) -> dict[str, Any]:
    return {"request_type_id": str(records.request_type_id), "values": VALUES}


def _steps(records: ApprovalRecords) -> dict[str, Any]:
    return {"steps": [user_step(1, records.colleague)]}


def _delegation(records: ApprovalRecords) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "delegate_user_id": str(records.colleague.user_id),
        "starts_at": now.isoformat(),
        "ends_at": (now + timedelta(days=3)).isoformat(),
    }


WORKFLOWS = "/api/v1/workflow-definitions"
WORKFLOW = f"{WORKFLOWS}/{{id}}"
VERSION = "/api/v1/workflow-versions/{id}"
TASKS = "/api/v1/approval-tasks"
TASK = f"{TASKS}/{{id}}"
INSTANCES = "/api/v1/workflow-instances"
DELEGATIONS = "/api/v1/approval-delegations"
FORMS = "/api/v1/form-definitions"
FORM = f"{FORMS}/{{id}}"
FORM_VERSION = "/api/v1/form-versions/{id}"
CATALOG = "/api/v1/request-catalog"
TYPES = "/api/v1/request-types"
TYPE = f"{TYPES}/{{id}}"
REQUESTS = "/api/v1/generic-requests"
REQUEST = f"{REQUESTS}/{{id}}"
VIEW, MANAGE = permissions.WORKFLOWS_VIEW, permissions.WORKFLOWS_MANAGE
ACT, OVERSEE = permissions.TASKS_ACT, permissions.REQUESTS_VIEW
FORMS_MANAGE, TYPES_MANAGE = permissions.FORMS_MANAGE, permissions.REQUEST_TYPES_MANAGE
RAISE = permissions.REQUESTS_CREATE
_RENAMED: Body = lambda _: {"version": 1, "name_ar": "تجريبي"}  # noqa: E731

ENDPOINTS: Final[list[ApprovalEndpoint]] = [
    Endpoint("GET", "/api/v1/approval-catalog", VIEW, "workflow"),
    Endpoint("GET", WORKFLOWS, VIEW, "workflow"),
    Endpoint("POST", WORKFLOWS, MANAGE, "workflow", _workflow),
    Endpoint("GET", WORKFLOW, VIEW, "workflow"),
    Endpoint("PATCH", WORKFLOW, MANAGE, "workflow", _RENAMED),
    Endpoint("GET", f"{WORKFLOW}/versions", VIEW, "workflow"),
    Endpoint("POST", f"{WORKFLOW}/versions", MANAGE, "workflow"),
    Endpoint("GET", VERSION, VIEW, "version"),
    Endpoint("PUT", f"{VERSION}/steps", MANAGE, "version", _steps),
    Endpoint("POST", f"{VERSION}/actions/publish", MANAGE, "version"),
    Endpoint("GET", TASKS, ACT, "task"),
    Endpoint("GET", f"{TASKS}/unassigned", MANAGE, "task"),
    Endpoint("GET", f"{TASKS}/pending-count", ACT, "task"),
    Endpoint("GET", TASK, ACT, "task"),
    Endpoint("POST", f"{TASK}/actions/approve", ACT, "task", lambda _: {}),
    Endpoint("POST", f"{TASK}/actions/reject", ACT, "task", _REASON),
    Endpoint("POST", f"{TASK}/actions/return", ACT, "task", _REASON),
    Endpoint("POST", f"{TASK}/actions/delegate", ACT, "task", _TO_COLLEAGUE),
    Endpoint("POST", f"{TASK}/actions/comment", ACT, "task", _REASON),
    Endpoint("POST", f"{TASK}/actions/reassign", MANAGE, "task", _TO_COLLEAGUE),
    Endpoint("GET", INSTANCES, OVERSEE, "instance"),
    Endpoint("GET", f"{INSTANCES}/{{id}}", MEMBER, "instance"),
    Endpoint("GET", DELEGATIONS, ACT, "delegation"),
    Endpoint("POST", DELEGATIONS, ACT, "delegation", _delegation),
    Endpoint("POST", f"{DELEGATIONS}/{{id}}/actions/revoke", ACT, "delegation"),
    Endpoint("GET", FORMS, VIEW, "form"),
    Endpoint("POST", FORMS, FORMS_MANAGE, "form", _form),
    Endpoint("GET", FORM, VIEW, "form"),
    Endpoint("PATCH", FORM, FORMS_MANAGE, "form", _RENAMED),
    Endpoint("GET", f"{FORM}/versions", VIEW, "form"),
    Endpoint("POST", f"{FORM}/versions", FORMS_MANAGE, "form"),
    Endpoint("GET", FORM_VERSION, VIEW, "form_version"),
    Endpoint(
        "PUT", f"{FORM_VERSION}/sections", FORMS_MANAGE, "form_version", lambda _: form_schema()
    ),
    Endpoint("POST", f"{FORM_VERSION}/actions/publish", FORMS_MANAGE, "form_version"),
    Endpoint("GET", TYPES, VIEW, "request_type"),
    Endpoint("POST", TYPES, TYPES_MANAGE, "request_type", _request_type),
    Endpoint("GET", TYPE, VIEW, "request_type"),
    Endpoint("PATCH", TYPE, TYPES_MANAGE, "request_type", _RENAMED),
    Endpoint("GET", CATALOG, RAISE, "request_type"),
    Endpoint("GET", f"{CATALOG}/{{id}}", RAISE, "request_type"),
    Endpoint("GET", REQUESTS, RAISE, "request"),
    Endpoint("POST", REQUESTS, RAISE, "request", _request),
    Endpoint("GET", REQUEST, RAISE, "request"),
    Endpoint("PATCH", REQUEST, RAISE, "request", lambda _: {"version": 1, "values": VALUES}),
    Endpoint("DELETE", REQUEST, RAISE, "request"),
    Endpoint("POST", f"{REQUEST}/actions/submit", RAISE, "request", lambda _: {"version": 1}),
    Endpoint("POST", f"{REQUEST}/actions/cancel", RAISE, "pending", lambda _: {"version": 1}),
]
# Endpoints that change the organization's set-up, or reach every approver's work: they need an
# organization-wide grant (D-072).
ORGANIZATION_WIDE: Final = frozenset(
    e.name
    for e in ENDPOINTS
    if e.permission in {MANAGE, FORMS_MANAGE, TYPES_MANAGE}
    and (e.method != "GET" or e.resource == "task")
)
