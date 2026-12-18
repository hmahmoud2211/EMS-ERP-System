"""The records that documents are linked to, as their modules see them (D-125).

A record type counts while its module is on in the caller's organization: a module that is
switched off shows no records, and so opens no documents and takes no links.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration, ConfigurationSource
from app.shared.services.linked_records import LinkTarget


class LinkedRecords:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self._configuration: Configuration | None = None

    async def target(self, record_type: str) -> LinkTarget | None:
        target = self.registry.document_links.targets.get(record_type)
        if target is None:
            return None
        if self._configuration is None:
            source = ConfigurationSource(
                self.registry.feature_flags, self.registry.configuration_reader
            )
            organization_id = self.caller.organization_id
            self._configuration = await source.for_organization(self.session, organization_id)
        return target if self._configuration.module_enabled(target.module_id) else None

    async def reads(self, record_type: str, record_id: uuid.UUID) -> bool:
        target = await self.target(record_type)
        return target is not None and await target.reads(self.session, self.caller, record_id)

    async def changes(self, record_type: str, record_id: uuid.UUID) -> bool:
        """Locks the record. Ask only about one the caller reads."""
        target = await self.target(record_type)
        return target is not None and await target.changes(self.session, self.caller, record_id)
