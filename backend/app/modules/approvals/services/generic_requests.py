"""Generic requests (D-026, D-090): a requester's own requests of a configurable type.

A request is created as a draft of an available request type, under its form's published version,
which it keeps. Values are checked on every save; a draft may leave fields empty. Submitting checks
them in full, numbers the request (the first time), and sends it into the request type's workflow;
a returned request is resubmitted into the same workflow version. The engine's hook moves it to its
outcome (`generic_hook.py`).

Someone else's request looks missing (`404`): approvers and overseers see it with its approval.
Locks follow the engine's order: the request's approval in progress first, then the request.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.approvals.enums import EDITABLE_STATUSES, REQUEST, RequestStatus
from app.modules.approvals.exceptions import ApprovalsError, approvals_error
from app.modules.approvals.models import GENERIC_REQUEST, GenericRequest
from app.modules.approvals.repositories.forms import FormRepository
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.schemas.generic_requests import (
    GenericRequestCancel,
    GenericRequestCreate,
    GenericRequestUpdate,
    Values,
)
from app.modules.approvals.services.audience import path_of
from app.modules.approvals.services.form_values import CleanValues, FormValues
from app.modules.approvals.services.forms import schema_of
from app.modules.approvals.services.generic_hook import REQUEST_NUMBERS, REQUEST_TYPE_FACT
from app.modules.approvals.services.request_files import file_owner, take_files
from app.modules.approvals.services.submissions import Submissions
from app.modules.settings.interface import allocate_number
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject
from app.shared.services.files.attachments import release
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found
from app.shared.services.scope import DataScope, OrgScope
from app.shared.services.versioning import ensure_version


class GenericRequestService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        self.session = session
        self.registry = registry
        self.access = access
        self.organization_id = access.organization_id
        self.user_id = access.principal.user_id
        self.repository = RequestRepository(session, self.organization_id)
        self.forms = FormRepository(session, OrgScope(self.organization_id, DataScope.ORGANIZATION))
        self.now = datetime.now(UTC)

    async def page(self, query: ListQuery) -> Page[GenericRequest]:
        return await self.repository.request_page(self.user_id, query)

    async def get(self, request_id: uuid.UUID) -> GenericRequest:
        record = await self.repository.generic_request(request_id)
        if record is None or record.requester_user_id != self.user_id:
            raise AppError(ErrorCode.NOT_FOUND)
        return record

    async def _locked(self, request_id: uuid.UUID, version: int | None) -> GenericRequest:
        """The caller's request, locked after its approval in progress, if any."""
        await self.get(request_id)
        instances = InstanceRepository(self.session, self.organization_id)
        await instances.open_for(GENERIC_REQUEST, request_id, lock=True)
        record = found(await self.repository.generic_request(request_id, lock=True))
        if version is not None:
            ensure_version(record.version, version)
        return record

    async def _available_form(self, request_type_id: uuid.UUID) -> uuid.UUID | None:
        """The published form of a request type the caller can raise now."""
        department_path = await path_of(self.session, self.registry, self.access)
        available = await self.repository.available(department_path, request_type_id)
        return available[0][1] if available else None

    async def _clean(self, record: GenericRequest, values: Values, *, complete: bool) -> None:
        version = found(await self.forms.version(record.form_version_id))
        checker = FormValues(self.session, self.organization_id)
        clean: CleanValues = await checker.clean(schema_of(version), values, complete=complete)
        record.values = clean.values
        record.amount = clean.amount
        record.currency_code = clean.currency_code
        if clean.files:
            await take_files(self.session, record, clean.files)

    async def create(self, payload: GenericRequestCreate) -> GenericRequest:
        request_type = await self.repository.request_type(payload.request_type_id)
        if request_type is None:
            detail = field_detail("request_type_id", FieldErrorCode.INVALID_REFERENCE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        form_version_id = await self._available_form(request_type.id)
        if form_version_id is None:
            raise approvals_error(ApprovalsError.REQUEST_TYPE_UNAVAILABLE)
        record = GenericRequest(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            request_type_id=request_type.id,
            form_version_id=form_version_id,
            requester_user_id=self.user_id,
            status=RequestStatus.DRAFT,
        )
        await self._clean(record, payload.values, complete=False)
        self.repository.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def update(self, request_id: uuid.UUID, payload: GenericRequestUpdate) -> GenericRequest:
        record = await self._locked(request_id, payload.version)
        if record.status not in EDITABLE_STATUSES:
            raise approvals_error(ApprovalsError.REQUEST_NOT_EDITABLE)
        await self._clean(record, payload.values, complete=False)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def delete(self, request_id: uuid.UUID) -> None:
        """Only a draft, which was never submitted, is deleted."""
        record = await self._locked(request_id, None)
        if record.status != RequestStatus.DRAFT:
            raise approvals_error(ApprovalsError.REQUEST_NOT_EDITABLE)
        await self.repository.delete(record)
        await release(self.session, file_owner(record))
        await self.session.commit()

    async def submit(self, request_id: uuid.UUID, version: int) -> GenericRequest:
        record = await self._locked(request_id, version)
        returned = record.status == RequestStatus.RETURNED
        status = REQUEST.target("submit", record.status)
        request_type = found(await self.repository.request_type(record.request_type_id))
        if not returned and await self._available_form(request_type.id) is None:
            raise approvals_error(ApprovalsError.REQUEST_TYPE_UNAVAILABLE)
        await self._clean(record, record.values, complete=True)
        if record.number is None:
            on = self.now.date()
            record.number = await allocate_number(
                self.session, REQUEST_NUMBERS, self.organization_id, on
            )
            record.submitted_at = self.now
        record.status = status
        subject = ApprovalSubject(
            entity_type=GENERIC_REQUEST,
            entity_id=record.id,
            organization_id=self.organization_id,
            requester_user_id=self.user_id,
            reference=record.number,
            amount=record.amount,
            currency_code=record.currency_code,
            facts={REQUEST_TYPE_FACT: request_type.code},
            request_type_id=request_type.id,
        )
        submissions = Submissions(self.session, self.registry, self.now)
        if returned:
            await submissions.resubmit(subject, self.user_id)
        else:
            await submissions.submit(subject, request_type.workflow_definition_id)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def cancel(self, request_id: uuid.UUID, payload: GenericRequestCancel) -> GenericRequest:
        """Withdraws a request once returned, or in review where its workflow allows it."""
        record = await self._locked(request_id, payload.version)
        REQUEST.target("cancel", record.status)
        submissions = Submissions(self.session, self.registry, self.now)
        await submissions.cancel(
            GENERIC_REQUEST, record.id, self.organization_id, self.user_id, payload.comment
        )
        await self.session.commit()
        await self.session.refresh(record)
        return record
