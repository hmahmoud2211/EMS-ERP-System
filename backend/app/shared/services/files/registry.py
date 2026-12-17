"""What modules declare about files (D-092): what uploads are for, and who may read their records'
files.

    registry.files.add_purposes("documents", VERSION_FILE)
    registry.files.add_owner("documents.document", may_read_document)

A file belongs to one record. Only that record's module knows who may see it, so a download asks
the module's `MayRead`. A record type without one lets nobody download. A higher module that goes on
with the record may let others read it as well (D-111):

    registry.files.add_reader("approvals.generic_request", may_fulfil)
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.files.kinds import FilePurpose

if TYPE_CHECKING:
    from app.core.permissions import Member

# Whether the member may read the record with this id, in their active organization.
type MayRead = Callable[[AsyncSession, Member, uuid.UUID], Awaitable[bool]]


class FileRegistryError(Exception):
    """Something was registered twice, or outside its module."""


@dataclass
class FileRegistry:
    purposes: dict[str, FilePurpose] = field(default_factory=dict)
    owners: dict[str, MayRead] = field(default_factory=dict)
    readers: dict[str, list[MayRead]] = field(default_factory=dict)

    def add_purposes(self, module_id: str, *purposes: FilePurpose) -> None:
        for purpose in purposes:
            self._check(module_id, purpose.code, self.purposes)
            self.purposes[purpose.code] = purpose

    def add_owner(self, module_id: str, entity_type: str, may_read: MayRead) -> None:
        self._check(module_id, entity_type, self.owners)
        self.owners[entity_type] = may_read

    def add_reader(self, entity_type: str, may_read: MayRead) -> None:
        """Somebody else who may read the files of a record that another module owns."""
        if entity_type not in self.owners:
            msg = f"{entity_type!r} has no owner"
            raise FileRegistryError(msg)
        self.readers.setdefault(entity_type, []).append(may_read)

    async def may_read(
        self, session: AsyncSession, member: Member, entity_type: str, entity_id: uuid.UUID
    ) -> bool:
        """Whether the record's module lets the member read it, or one that goes on with it."""
        owner = self.owners.get(entity_type)
        if owner is None:
            return False
        for may_read in (owner, *self.readers.get(entity_type, ())):
            if await may_read(session, member, entity_id):
                return True
        return False

    @staticmethod
    def _check(
        module_id: str, code: str, known: dict[str, FilePurpose] | dict[str, MayRead]
    ) -> None:
        if not code.startswith(f"{module_id}."):
            msg = f"{code!r} is outside module {module_id!r}"
            raise FileRegistryError(msg)
        if code in known:
            msg = f"{code!r} is already registered"
            raise FileRegistryError(msg)
