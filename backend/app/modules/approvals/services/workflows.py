"""Workflow definitions, and the catalog of what the installed modules offer them (D-089).

A workflow belongs to the whole organization: changing one needs an organization-wide grant.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.access.interface import RoleSummary, staff_roles
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import WorkflowDefinition, WorkflowVersion
from app.modules.approvals.repositories.workflows import WorkflowRepository
from app.modules.approvals.schemas.workflows import (
    ApprovableTypeRead,
    ApprovalCatalog,
    FactRead,
    ResolverRead,
    WorkflowDefinitionCreate,
    WorkflowDefinitionUpdate,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, ensure_named, found, merged, record_scope
from app.shared.services.versioning import ensure_version

_NAMES = ("name_en", "name_ar")


async def catalog(
    session: AsyncSession, access: AccessContext, registry: ModuleRegistry
) -> ApprovalCatalog:
    types = [
        ApprovableTypeRead(
            entity_type=approvable.entity_type,
            facts=[
                FactRead(name=fact.name, kind=fact.kind, choices=list(fact.choices))
                for fact in approvable.all_facts.values()
            ],
        )
        for approvable in sorted(registry.approvals.types.values(), key=lambda t: t.entity_type)
    ]
    resolvers = [
        ResolverRead(code=resolver.code, config_schema=resolver.config.model_json_schema())
        for resolver in sorted(registry.approvals.resolvers.values(), key=lambda r: r.code)
    ]
    roles = await staff_roles(session, access.organization_id)
    return ApprovalCatalog(
        entity_types=types,
        resolvers=resolvers,
        roles=[RoleSummary.model_validate(role) for role in roles],
    )


class WorkflowService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        self.session = session
        self.access = access
        self.registry = registry
        self.repository = WorkflowRepository(session, record_scope(access))

    async def page(self, query: ListQuery) -> Page[WorkflowDefinition]:
        return await self.repository.page(query)

    async def get(self, definition_id: uuid.UUID, *, lock: bool = False) -> WorkflowDefinition:
        return found(await self.repository.definition(definition_id, lock=lock))

    async def create(self, payload: WorkflowDefinitionCreate) -> WorkflowDefinition:
        ensure_named(payload.model_dump(), *_NAMES)
        if payload.entity_type not in self.registry.approvals.types:
            detail = field_detail(
                "entity_type",
                FieldErrorCode.INVALID_CHOICE,
                message_key="errors.approvals.unknown_entity_type",
            )
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        organization_id = self.access.organization_id
        definition = WorkflowDefinition(
            id=uuid.uuid7(), organization_id=organization_id, **payload.model_dump()
        )
        draft = WorkflowVersion(
            organization_id=organization_id,
            workflow_definition_id=definition.id,
            version_no=1,
            status=VersionStatus.DRAFT,
        )
        unique = {"uq_workflow_definitions_organization_id_code": "code"}
        async with guarded_write(self.session, unique):
            self.repository.add(definition)
            await self.session.flush()
            self.repository.add(draft)
        await self.session.commit()
        return definition

    async def update(
        self, definition_id: uuid.UUID, payload: WorkflowDefinitionUpdate
    ) -> WorkflowDefinition:
        definition = await self.get(definition_id)
        ensure_version(definition.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(definition, changes, *_NAMES), *_NAMES)
        apply(definition, changes)
        await self.session.commit()
        await self.session.refresh(definition)  # `updated_at` is set by the database.
        return definition
