"""Generic-request records for tests: forms, request types, and requests (D-090); and the approval
of another module's records, over the API (D-104).

The records are made directly, as the services would leave them, so a test of one endpoint does not
depend on the others.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, Final

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import RequestStatus, VersionStatus
from app.modules.approvals.models import (
    GENERIC_REQUEST,
    FormDefinition,
    FormVersion,
    GenericRequest,
    RequestType,
)
from app.modules.approvals.services.generic_hook import REQUEST_TYPE_FACT
from app.modules.approvals.services.submissions import Submissions
from app.modules.approvals.tests.support import Person, latest_task, published_workflow, user_step
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject
from tests.support.access import Caller

PURPOSE: Final = {"key": "purpose", "type": "text", "label_en": "Purpose", "required": True}
VALUES: Final = {"purpose": "Synthetic purpose"}


def section(*fields: dict[str, Any], key: str = "details") -> dict[str, Any]:
    return {"key": key, "title_en": "Synthetic section", "fields": list(fields)}


def form_schema(*fields: dict[str, Any]) -> dict[str, Any]:
    return {"sections": [section(*(fields or (PURPOSE,)))]}


async def form_version(
    session: AsyncSession,
    organization_id: uuid.UUID,
    schema: dict[str, Any] | None = None,
    *,
    status: VersionStatus = VersionStatus.PUBLISHED,
    definition_id: uuid.UUID | None = None,
    version_no: int = 1,
) -> FormVersion:
    """A version of a new form, or of `definition_id`: by default published, with `PURPOSE`."""
    if definition_id is None:
        definition = FormDefinition(
            id=uuid.uuid7(),
            organization_id=organization_id,
            code=f"synthetic_{uuid.uuid7().hex[-12:]}",
            name_en="Synthetic form",
        )
        session.add(definition)
        await session.flush()
        definition_id = definition.id
    published = status == VersionStatus.PUBLISHED
    version = FormVersion(
        id=uuid.uuid7(),
        organization_id=organization_id,
        form_definition_id=definition_id,
        version_no=version_no,
        status=status,
        schema=form_schema() if schema is None else schema,
        published_at=datetime.now(UTC) if published else None,
    )
    session.add(version)
    await session.flush()
    return version


async def request_type(
    session: AsyncSession,
    organization_id: uuid.UUID,
    workflow_id: uuid.UUID,
    form_definition_id: uuid.UUID | None,
    **values: Any,
) -> RequestType:
    defaults = {
        "code": f"synthetic_{uuid.uuid7().hex[-12:]}",
        "name_en": "Synthetic request type",
        "entity_type": GENERIC_REQUEST,
    }
    record = RequestType(
        id=uuid.uuid7(),
        organization_id=organization_id,
        form_definition_id=form_definition_id,
        workflow_definition_id=workflow_id,
        **(defaults | values),
    )
    session.add(record)
    await session.flush()
    return record


async def kind_of_request(
    session: AsyncSession, organization_id: uuid.UUID, *approvers: Person, **values: Any
) -> uuid.UUID:
    """What people ask for with a form, for other modules' tests. Without approvers, a request is
    approved as it is sent."""
    steps = [user_step(number, each) for number, each in enumerate(approvers, start=1)]
    workflow_id = await published_workflow(
        session, organization_id, steps, entity_type=GENERIC_REQUEST
    )
    version = await form_version(session, organization_id)
    kind = await request_type(
        session, organization_id, workflow_id, version.form_definition_id, **values
    )
    kind_id = kind.id
    await session.commit()
    return kind_id


async def draft_request(
    session: AsyncSession,
    kind: RequestType,
    version: FormVersion,
    requester: Person,
    values: dict[str, Any] | None = None,
    **state: Any,
) -> GenericRequest:
    """The requester's draft, with `VALUES` unless given: `state` sets other columns."""
    record = GenericRequest(
        id=uuid.uuid7(),
        organization_id=kind.organization_id,
        request_type_id=kind.id,
        form_version_id=version.id,
        requester_user_id=requester.user_id,
        values=dict(VALUES) if values is None else values,
        **({"status": RequestStatus.DRAFT} | state),
    )
    session.add(record)
    await session.flush()
    return record


async def numbered_request(
    session: AsyncSession, organization_id: uuid.UUID, requester: Person, number: str, **names: str
) -> uuid.UUID:
    """A request in review, of a new type with these names, for other modules' tests. It has no
    approval: use `submitted_request` for one."""
    workflow_id = await published_workflow(session, organization_id, [user_step(1, requester)])
    version = await form_version(session, organization_id)
    kind = await request_type(
        session, organization_id, workflow_id, version.form_definition_id, **names
    )
    state: dict[str, Any] = {"status": RequestStatus.IN_REVIEW, "submitted_at": datetime.now(UTC)}
    record = await draft_request(session, kind, version, requester, number=number, **state)
    await session.commit()
    return record.id


async def sent_generic_request(
    session: AsyncSession, organization_id: uuid.UUID, requester: Person, request_type_id: uuid.UUID
) -> uuid.UUID:
    """An approved request of the type, for other modules' tests. It has no approval. Not
    committed."""
    version = await form_version(session, organization_id)
    kind = await session.get_one(RequestType, request_type_id)
    state: dict[str, Any] = {"status": RequestStatus.APPROVED, "submitted_at": datetime.now(UTC)}
    number = f"REQ-TEST-{uuid.uuid7().hex[-8:].upper()}"
    record = await draft_request(session, kind, version, requester, number=number, **state)
    return record.id


async def submitted_request(
    session: AsyncSession,
    registry: ModuleRegistry,
    kind: RequestType,
    version: FormVersion,
    requester: Person,
) -> GenericRequest:
    """A request in review, as the service leaves it after its first submit (at version 1)."""
    number = f"REQ-TEST-{uuid.uuid7().hex[-8:].upper()}"
    submitted: dict[str, Any] = {"number": number, "submitted_at": datetime.now(UTC)}
    record = await draft_request(
        session, kind, version, requester, status=RequestStatus.IN_REVIEW, **submitted
    )
    subject = ApprovalSubject(
        entity_type=GENERIC_REQUEST,
        entity_id=record.id,
        organization_id=kind.organization_id,
        requester_user_id=requester.user_id,
        reference=number,
        facts={REQUEST_TYPE_FACT: kind.code},
        request_type_id=kind.id,
    )
    await Submissions(session, registry).submit(subject, kind.workflow_definition_id)
    return record


async def approved_through(
    session: AsyncSession,
    organization_id: uuid.UUID,
    entity_type: str,
    *approvers: Person,
    cancellable: bool = True,
) -> uuid.UUID:
    """Sets up, and commits, the approval of a module's records by each approver in turn. Returns
    the request type."""
    steps = [user_step(number, each) for number, each in enumerate(approvers, start=1)]
    workflow_id = await published_workflow(
        session, organization_id, steps, entity_type=entity_type, cancellable_in_review=cancellable
    )
    kind = await request_type(session, organization_id, workflow_id, None, entity_type=entity_type)
    kind_id = kind.id
    await session.commit()
    return kind_id


async def decide_latest(
    client: httpx.AsyncClient,
    session: AsyncSession,
    approver: Person,
    caller: Caller,
    action: str = "approve",
) -> httpx.Response:
    """The approver decides their latest task, as `caller`, who may act on tasks."""
    task_id = await latest_task(session, approver)
    url = f"/api/v1/approval-tasks/{task_id}/actions/{action}"
    return await client.post(url, headers=caller.headers, json={"comment": "Synthetic reason"})
