"""Request types, and the catalog requesters raise requests from (D-090).

A request type routes one registered entity type through a workflow of the same type. A generic
request type (`approvals.generic_request`) names the form it is captured with; a module's own
record type has its own screen, and no form. One may be for a single department (D-111). The catalog
lists the types the caller can raise now: active, for them, with an active, published workflow and,
for a generic type, form.
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.approvals.models import GENERIC_REQUEST, RequestType
from app.modules.approvals.repositories.forms import FormRepository
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.repositories.workflows import WorkflowRepository
from app.modules.approvals.schemas.request_types import (
    CatalogEntry,
    CatalogForm,
    RequestCatalog,
    RequestTypeCreate,
    RequestTypeUpdate,
)
from app.modules.approvals.services.audience import path_of
from app.modules.approvals.services.forms import schema_of
from app.modules.organizations.interface import Department, find
from app.shared.registries import ModuleRegistry
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ReferenceCheck,
    apply,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.scope import DataScope, OrgScope
from app.shared.services.versioning import ensure_version

_NAMES = ("name_en", "name_ar")


def _key(name: str) -> str:
    return f"errors.approvals.{name}"


class RequestTypeService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        self.session = session
        self.access = access
        self.registry = registry
        organization_id = access.organization_id
        self.repository = RequestRepository(session, organization_id)
        whole = OrgScope(organization_id, DataScope.ORGANIZATION)
        self.whole = whole
        self.forms = FormRepository(session, whole)
        self.workflows = WorkflowRepository(session, whole)

    async def page(self, query: ListQuery) -> Page[RequestType]:
        return await self.repository.type_page(query)

    async def get(self, type_id: uuid.UUID) -> RequestType:
        return found(await self.repository.request_type(type_id))

    async def create(self, payload: RequestTypeCreate) -> RequestType:
        organization_wide_scope(self.access)
        values = payload.model_dump()
        ensure_named(values, *_NAMES)
        await self._check(values)
        await self._check_department(values["department_id"])
        request_type = RequestType(organization_id=self.access.organization_id, **values)
        async with guarded_write(self.session, {"uq_request_types_organization_id_code": "code"}):
            self.repository.add(request_type)
        await self.session.commit()
        return request_type

    async def update(self, type_id: uuid.UUID, payload: RequestTypeUpdate) -> RequestType:
        organization_wide_scope(self.access)
        request_type = await self.get(type_id)
        ensure_version(request_type.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(request_type, changes, *_NAMES), *_NAMES)
        keys = ("entity_type", "form_definition_id", "workflow_definition_id")
        await self._check(merged(request_type, changes, *keys))
        department_id = merged(request_type, changes, "department_id")["department_id"]
        if department_id != request_type.department_id:
            await self._check_department(department_id)
        apply(request_type, changes)
        await self.session.commit()
        await self.session.refresh(request_type)  # `updated_at` is set by the database.
        return request_type

    async def _check(self, values: dict[str, Any]) -> None:
        """The entity type is registered, the workflow routes it, and a generic type has a form."""
        details: list[ErrorDetail] = []
        entity_type = values["entity_type"]
        if entity_type not in self.registry.approvals.types:
            key = _key("unknown_entity_type")
            details.append(
                field_detail("entity_type", FieldErrorCode.INVALID_CHOICE, message_key=key)
            )
        workflow = await self.workflows.definition(values["workflow_definition_id"])
        if workflow is None:
            details.append(field_detail("workflow_definition_id", FieldErrorCode.INVALID_REFERENCE))
        elif workflow.entity_type != entity_type:
            key = _key("request_type_workflow")
            details.append(
                field_detail(
                    "workflow_definition_id", FieldErrorCode.INVALID_CHOICE, message_key=key
                )
            )
        form_id = values["form_definition_id"]
        if (form_id is not None) != (entity_type == GENERIC_REQUEST):
            code = FieldErrorCode.REQUIRED if form_id is None else FieldErrorCode.INVALID_CHOICE
            key = _key("request_type_form")
            details.append(field_detail("form_definition_id", code, message_key=key))
        elif form_id is not None and await self.forms.definition(form_id) is None:
            details.append(field_detail("form_definition_id", FieldErrorCode.INVALID_REFERENCE))
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)

    async def _check_department(self, department_id: uuid.UUID | None) -> None:
        if department_id is None:
            return
        references = ReferenceCheck()
        department = await find(self.session, self.whole, Department, department_id)
        references.check("department_id", department)
        references.raise_if_any()

    async def catalog(self) -> RequestCatalog:
        available = await self.repository.available(await self._department_path())
        return RequestCatalog(items=[_entry(request_type) for request_type, _ in available])

    async def catalog_form(self, type_id: uuid.UUID) -> CatalogForm:
        """A generic request type the caller may raise, with its published form; `404` for
        another type, or one that can't take a request now."""
        entries = [
            (request_type, form)
            for request_type, form in await self.repository.available(
                await self._department_path(), type_id
            )
            if form is not None
        ]
        if not entries:
            raise AppError(ErrorCode.NOT_FOUND)
        request_type, form_version_id = entries[0]
        version = found(await self.forms.version(form_version_id))
        return CatalogForm(
            **_entry(request_type).model_dump(),
            form_version_id=version.id,
            sections=schema_of(version).sections,
        )

    async def _department_path(self) -> str | None:
        return await path_of(self.session, self.registry, self.access)


def _entry(request_type: RequestType) -> CatalogEntry:
    return CatalogEntry.model_validate(request_type)
