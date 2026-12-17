"""Builds the read models of generic requests, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection
from typing import TypedDict

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import InstanceStatus, RequestStatus
from app.modules.approvals.models import GENERIC_REQUEST, GenericRequest, WorkflowInstance
from app.modules.approvals.repositories.forms import FormRepository
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.schemas.generic_requests import (
    ApprovalStateRead,
    GenericRequestDetail,
    GenericRequestListItem,
    GenericRequestRead,
    RequestForm,
    ValueName,
    Values,
)
from app.modules.approvals.schemas.request_types import RequestTypeSummary
from app.modules.approvals.services.forms import schema_of
from app.modules.approvals.services.request_files import file_owner
from app.modules.approvals.services.value_names import value_names
from app.shared.schemas.files import FileRead
from app.shared.schemas.money import money
from app.shared.services.files.attachments import files_of
from app.shared.services.scope import DataScope, OrgScope


class FilledIn(TypedDict):
    """A request's form as filled in, the same for its requester and its approvers."""

    values: Values
    form: RequestForm
    names: dict[uuid.UUID, ValueName]
    files: list[FileRead]


class RequestViews:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.requests = RequestRepository(session, organization_id)
        self.forms = FormRepository(session, OrgScope(organization_id, DataScope.ORGANIZATION))
        self.instances = InstanceRepository(session, organization_id)

    async def list_items(self, records: Collection[GenericRequest]) -> list[GenericRequestListItem]:
        types = await self.requests.types_by_id({record.request_type_id for record in records})
        return [
            GenericRequestListItem(
                id=record.id,
                number=record.number,
                request_type=RequestTypeSummary.model_validate(types[record.request_type_id]),
                status=RequestStatus(record.status),
                amount=money(record.amount, record.currency_code),
                submitted_at=record.submitted_at,
                created_at=record.created_at,
                updated_at=record.updated_at,
            )
            for record in records
        ]

    async def _filled_in(self, record: GenericRequest) -> FilledIn:
        versions = await self.forms.versions_by_id({record.form_version_id})
        version = versions[record.form_version_id]
        schema = schema_of(version)
        form = RequestForm(id=version.id, version_no=version.version_no, sections=schema.sections)
        return FilledIn(
            values=record.values,
            form=form,
            names=await value_names(self.session, record, schema),
            files=await self._files(record),
        )

    async def _files(self, record: GenericRequest) -> list[FileRead]:
        files = await files_of(self.session, file_owner(record))
        return [FileRead.model_validate(file) for file in files]

    async def read(self, record: GenericRequest) -> GenericRequestRead:
        [item] = await self.list_items([record])
        latest = await self.instances.latest_for(GENERIC_REQUEST, record.id)
        return GenericRequestRead(
            **item.model_dump(),
            **await self._filled_in(record),
            approval=_approval(latest) if latest is not None else None,
            version=record.version,
        )

    async def detail_for(self, instance: WorkflowInstance) -> GenericRequestDetail | None:
        """The generic request an approval is about, if it is one."""
        if instance.entity_type != GENERIC_REQUEST:
            return None
        record = await self.requests.generic_request(instance.entity_id)
        return None if record is None else await self.detail(record)

    async def detail(self, record: GenericRequest) -> GenericRequestDetail:
        """The request as whoever decides on it, or does what it asks for, reads it."""
        [item] = await self.list_items([record])
        return GenericRequestDetail(
            id=record.id,
            number=record.number,
            request_type=item.request_type,
            **await self._filled_in(record),
        )


def _approval(instance: WorkflowInstance) -> ApprovalStateRead:
    return ApprovalStateRead(
        workflow_instance_id=instance.id,
        status=InstanceStatus(instance.status),
        current_step_order=instance.current_step_order,
        submitted_at=instance.submitted_at,
        completed_at=instance.completed_at,
    )
