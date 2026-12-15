"""Form definitions and their versions (Rule §14, D-090), administered like workflows.

A form belongs to the whole organization: changing one needs an organization-wide grant. A draft's
sections are replaced whole, after `FormChecker` passes them; publishing freezes the draft and
retires the published version. A request keeps the version it was created under.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.exceptions import ApprovalsError, approvals_error
from app.modules.approvals.models import FormDefinition, FormVersion
from app.modules.approvals.repositories.forms import FormRepository
from app.modules.approvals.schemas.form_admin import (
    FormDefinitionCreate,
    FormDefinitionUpdate,
    FormVersionRead,
)
from app.modules.approvals.schemas.forms import FormSchema
from app.modules.approvals.services.form_checks import FormChecker
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, ensure_named, found, merged, record_scope
from app.shared.services.versioning import ensure_version

_NAMES = ("name_en", "name_ar")


def schema_of(version: FormVersion) -> FormSchema:
    return FormSchema.model_validate(version.schema)


def version_read(version: FormVersion) -> FormVersionRead:
    return FormVersionRead(
        id=version.id,
        form_definition_id=version.form_definition_id,
        version_no=version.version_no,
        status=VersionStatus(version.status),
        published_at=version.published_at,
        published_by_id=version.published_by_id,
        created_at=version.created_at,
        sections=schema_of(version).sections,
    )


class FormService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.repository = FormRepository(session, record_scope(access))

    async def page(self, query: ListQuery) -> Page[FormDefinition]:
        return await self.repository.page(query)

    async def get(self, definition_id: uuid.UUID, *, lock: bool = False) -> FormDefinition:
        return found(await self.repository.definition(definition_id, lock=lock))

    async def create(self, payload: FormDefinitionCreate) -> FormDefinition:
        ensure_named(payload.model_dump(), *_NAMES)
        organization_id = self.access.organization_id
        definition = FormDefinition(
            id=uuid.uuid7(), organization_id=organization_id, **payload.model_dump()
        )
        draft = FormVersion(
            organization_id=organization_id,
            form_definition_id=definition.id,
            version_no=1,
            status=VersionStatus.DRAFT,
            schema=FormSchema().model_dump(mode="json"),
        )
        async with guarded_write(
            self.session, {"uq_form_definitions_organization_id_code": "code"}
        ):
            self.repository.add(definition)
            await self.session.flush()
            self.repository.add(draft)
        await self.session.commit()
        return definition

    async def update(
        self, definition_id: uuid.UUID, payload: FormDefinitionUpdate
    ) -> FormDefinition:
        definition = await self.get(definition_id)
        ensure_version(definition.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(definition, changes, *_NAMES), *_NAMES)
        apply(definition, changes)
        await self.session.commit()
        await self.session.refresh(definition)  # `updated_at` is set by the database.
        return definition

    async def versions_of(self, definition_id: uuid.UUID) -> list[FormVersion]:
        await self.get(definition_id)
        return await self.repository.versions(definition_id)

    async def version(self, version_id: uuid.UUID, *, lock: bool = False) -> FormVersion:
        return found(await self.repository.version(version_id, lock=lock))

    async def _draft(self, version_id: uuid.UUID) -> FormVersion:
        """The version, locked with its form; `409` unless it is a draft."""
        version = await self.version(version_id)
        await self.get(version.form_definition_id, lock=True)
        version = await self.version(version_id, lock=True)
        if version.status != VersionStatus.DRAFT:
            raise approvals_error(ApprovalsError.VERSION_NOT_DRAFT)
        return version

    async def create_draft(self, definition_id: uuid.UUID) -> FormVersion:
        """A new draft, with the published version's sections if there is one."""
        await self.get(definition_id, lock=True)
        if await self.repository.version_in(definition_id, VersionStatus.DRAFT) is not None:
            raise approvals_error(ApprovalsError.DRAFT_EXISTS)
        published = await self.repository.version_in(definition_id, VersionStatus.PUBLISHED)
        draft = FormVersion(
            id=uuid.uuid7(),
            organization_id=self.access.organization_id,
            form_definition_id=definition_id,
            version_no=await self.repository.last_version_no(definition_id) + 1,
            status=VersionStatus.DRAFT,
            schema=published.schema if published else FormSchema().model_dump(mode="json"),
        )
        self.repository.add(draft)
        await self.session.commit()
        return draft

    async def replace_sections(self, version_id: uuid.UUID, payload: FormSchema) -> FormVersion:
        version = await self._draft(version_id)
        await FormChecker(self.session).check(payload)
        version.schema = payload.model_dump(mode="json", by_alias=True, exclude_none=True)
        await self.session.commit()
        await self.session.refresh(version)
        return version

    async def publish(self, version_id: uuid.UUID) -> FormVersion:
        version = await self._draft(version_id)
        if not schema_of(version).sections:
            raise approvals_error(ApprovalsError.VERSION_EMPTY)
        current = await self.repository.version_in(
            version.form_definition_id, VersionStatus.PUBLISHED
        )
        if current is not None:
            current.status = VersionStatus.RETIRED
            await self.session.flush()
        version.status = VersionStatus.PUBLISHED
        version.published_at = datetime.now(UTC)
        version.published_by_id = self.access.principal.user_id
        await self.session.commit()
        await self.session.refresh(version)
        return version
