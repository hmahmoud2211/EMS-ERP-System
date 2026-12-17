"""The lists that an organization sets up for its CRM (D-121). They are everybody's, so changing
them needs an organization-wide grant."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.crm.models import CatalogEntry
from app.modules.crm.schemas.catalogs import CatalogCreate, CatalogUpdate
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import guarded_write
from app.shared.services.records import (
    apply,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.versioning import ensure_version

NAMES = ("name_en", "name_ar")


def unique_names(model: type[CatalogEntry]) -> dict[str, str]:
    table = model.__tablename__
    return {f"uq_{table}_organization_id_{name}": name for name in NAMES}


class CatalogService[EntryT: CatalogEntry]:
    def __init__(self, session: AsyncSession, access: AccessContext, model: type[EntryT]) -> None:
        self.session = session
        self.organization_id = organization_wide_scope(access).organization_id
        self.model = model
        self.entries = RecordRepository(session, model, self.organization_id)

    async def create(self, payload: CatalogCreate) -> EntryT:
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        entry = self.model(id=uuid.uuid7(), organization_id=self.organization_id, **values)
        async with guarded_write(self.session, unique_names(self.model)):
            self.session.add(entry)
        return await self._committed(entry)

    async def update(self, entry_id: uuid.UUID, payload: CatalogUpdate) -> EntryT:
        entry = found(await self.entries.get(entry_id, lock=True))
        ensure_version(entry.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(entry, changes, *NAMES), *NAMES)
        async with guarded_write(self.session, unique_names(self.model)):
            apply(entry, changes)
        return await self._committed(entry)

    async def _committed(self, entry: EntryT) -> EntryT:
        await self.session.commit()
        await self.session.refresh(entry)
        return entry
