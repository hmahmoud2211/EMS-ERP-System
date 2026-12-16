"""The lists an organization keeps for its other records to choose from, such as its employment
types (Rule §4, D-100).

Each entry has a code, a name in either language, and a status: an inactive one can't be newly
chosen, and stays on the records that already have it. A module declares its list:

    class EmploymentTypeService(CatalogService[EmploymentType]):
        model = EmploymentType
        constraints = {"uq_employment_types_organization_id_code": "code"}

A list is the whole organization's. Whoever may read it at any scope reads all of it, and changing
it needs an organization-wide grant.

A list whose entries have rules or parts of their own overrides `_write`, where the changes are.
"""

import uuid
from collections.abc import Mapping
from typing import Any, ClassVar, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ACTIVE,
    INACTIVE,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.versioning import ensure_version

NAMES: Final = ("name_en", "name_ar")


class CatalogService[ModelT]:
    model: ClassVar[type[Any]]
    # Constraint name -> request field, for violations reported by the database.
    constraints: ClassVar[Mapping[str, str]]

    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.records: RecordRepository[ModelT] = RecordRepository(
            session, self.model, access.organization_id
        )

    async def page(self, query: ListQuery) -> Page[ModelT]:
        return await self.records.page(query)

    async def get(self, record_id: uuid.UUID) -> ModelT:
        return found(await self.records.get(record_id))

    async def create(self, payload: RequestSchema) -> ModelT:
        scope = organization_wide_scope(self.access)
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        record: ModelT = self.model(id=uuid.uuid7(), organization_id=scope.organization_id)
        await self._write(record, values)
        return await self._committed(record)

    async def update(self, record_id: uuid.UUID, payload: UpdateSchema) -> ModelT:
        record = await self._to_change(record_id)
        ensure_version(record.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(record, changes, *NAMES), *NAMES)
        await self._write(record, changes)
        return await self._committed(record)

    async def activate(self, record_id: uuid.UUID, version: int) -> ModelT:
        record = await self._to_change(record_id)
        change_status(record, ACTIVE, version)
        return await self._committed(record)

    async def deactivate(self, record_id: uuid.UUID, version: int) -> ModelT:
        record = await self._to_change(record_id)
        change_status(record, INACTIVE, version)
        return await self._committed(record)

    async def delete(self, record_id: uuid.UUID) -> None:
        """Only an entry nothing refers to: one in use is deactivated instead."""
        record = await self._to_change(record_id)
        await delete_unreferenced(self.session, record)
        await self.session.commit()

    async def _write(self, record: ModelT, changes: Mapping[str, Any]) -> None:
        async with guarded_write(self.session, self.constraints):
            apply(record, changes)
            self.session.add(record)

    async def _to_change(self, record_id: uuid.UUID) -> Any:
        organization_wide_scope(self.access)
        return found(await self.records.get(record_id, lock=True))

    async def _committed(self, record: ModelT) -> ModelT:
        await self.session.commit()
        await self.session.refresh(record)  # `updated_at` is set by the database.
        return record
