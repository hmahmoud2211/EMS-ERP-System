"""A synthetic kind of record that documents are linked to, for the module's own tests (D-125).

A shelf is an id in memory with the people who read it and those who change it. Its module, `tests`,
has a flag like any other, so it can be switched off.
"""

import uuid
from dataclasses import dataclass, field
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.approvals.tests.support import Person
from app.modules.documents.models import DocumentLink
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.linked_records import LinkTarget

SHELF: Final = "tests.shelf"


@dataclass
class Shelves:
    # Whether the `tests` module is on, in every organization.
    on: bool = True
    readers: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)
    changers: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)
    # The shelves that were locked to be changed, in order.
    locked: list[uuid.UUID] = field(default_factory=list)

    def register(self, registry: ModuleRegistry) -> None:
        registry.add_feature_flags("tests", FeatureFlagDefinition("module.tests", default=self.on))
        registry.document_links.add_targets("tests", LinkTarget(SHELF, self.reads, self.changes))

    def shelf(
        self, *, readers: tuple[Person, ...] = (), changers: tuple[Person, ...] = ()
    ) -> uuid.UUID:
        """Whoever changes a shelf reads it too."""
        shelf_id = uuid.uuid7()
        self.changers[shelf_id] = {person.user_id for person in changers}
        self.readers[shelf_id] = {person.user_id for person in readers} | self.changers[shelf_id]
        return shelf_id

    async def reads(self, _: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        return caller.principal.user_id in self.readers.get(record_id, set())

    async def changes(self, _: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        self.locked.append(record_id)
        return caller.principal.user_id in self.changers.get(record_id, set())


async def link(
    session: AsyncSession,
    organization_id: uuid.UUID,
    document_id: uuid.UUID,
    record_id: uuid.UUID,
    record_type: str = SHELF,
) -> uuid.UUID:
    """The document linked to the record, as the service would leave it."""
    row = DocumentLink(
        id=uuid.uuid7(),
        organization_id=organization_id,
        document_id=document_id,
        record_type=record_type,
        record_id=record_id,
    )
    session.add(row)
    await session.commit()
    return row.id
