"""Document categories and retention policies: the lists documents refer to (D-092). They are the
whole organization's, so changing them needs an organization-wide grant."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.documents.models import DocumentCategory, RetentionPolicy
from app.modules.documents.repositories.catalogs import CatalogRepository
from app.modules.documents.repositories.documents import DocumentRepository
from app.modules.documents.schemas.catalogs import (
    CategoryCreate,
    CategoryUpdate,
    RetentionPolicyCreate,
    RetentionPolicyUpdate,
)
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    apply,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.versioning import ensure_version

_NAMES = ("name_en", "name_ar")


class CatalogService[RecordT: (DocumentCategory, RetentionPolicy)]:
    def __init__(self, session: AsyncSession, access: AccessContext, model: type[RecordT]) -> None:
        organization_id = access.organization_id
        self.session = session
        self.access = access
        self.organization_id = organization_id
        self.model: type[RecordT] = model
        self.repository: CatalogRepository[RecordT] = CatalogRepository(
            session, organization_id, model
        )
        self.policies = CatalogRepository(session, organization_id, RetentionPolicy)

    async def page(self, query: ListQuery) -> Page[RecordT]:
        return await self.repository.page(query)

    async def get(self, record_id: uuid.UUID) -> RecordT:
        return found(await self.repository.get(record_id))

    async def create(self, payload: CategoryCreate | RetentionPolicyCreate) -> RecordT:
        organization_wide_scope(self.access)
        values = payload.model_dump()
        ensure_named(values, *_NAMES)
        await self._check_policy(values)
        record = self.model(id=uuid.uuid7(), organization_id=self.organization_id, **values)
        unique_code = f"uq_{self.model.__tablename__}_organization_id_code"
        async with guarded_write(self.session, {unique_code: "code"}):
            self.repository.add(record)
        await self.session.commit()
        return record

    async def update(
        self, record_id: uuid.UUID, payload: CategoryUpdate | RetentionPolicyUpdate
    ) -> RecordT:
        organization_wide_scope(self.access)
        record = await self.get(record_id)
        ensure_version(record.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(record, changes, *_NAMES), *_NAMES)
        await self._check_policy(changes)
        apply(record, changes)
        if {"retain_days", "action"} & changes.keys():
            await DocumentRepository(self.session, self.organization_id).reopen_retention(record.id)
        await self.session.commit()
        await self.session.refresh(record)  # `updated_at` is set by the database.
        return record

    async def _check_policy(self, values: dict[str, Any]) -> None:
        """A category's new retention policy is the organization's, and active."""
        policy_id = values.get("retention_policy_id")
        if policy_id is not None:
            await chosen(self.policies, "retention_policy_id", policy_id)


async def chosen[RecordT: (DocumentCategory, RetentionPolicy)](
    repository: CatalogRepository[RecordT], field: str, record_id: uuid.UUID
) -> RecordT:
    """The active record a request refers to, or `422` for the field."""
    record = await repository.get(record_id)
    if record is not None and record.active:
        return record
    missing = record is None
    code = FieldErrorCode.INVALID_REFERENCE if missing else FieldErrorCode.INACTIVE_REFERENCE
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])
