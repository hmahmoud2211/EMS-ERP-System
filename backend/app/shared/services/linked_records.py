"""The records that library documents can be linked to, and who may read and change them (D-125).

A module whose records keep documents from the library declares each type of them:

    registry.document_links.add_targets("crm", LinkTarget("crm.customer", reads, changes))

`reads` says whether the caller sees the record. `changes` says whether they may change what
belongs to it, and locks the record first, so that a new link and the record's deletion wait for
each other. The documents module keeps the links and asks these, without importing the module.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.core.permissions import Caller

# Whether the caller may read, or change, the record with this id, in their active organization.
type RecordCheck = Callable[[AsyncSession, Caller, uuid.UUID], Awaitable[bool]]


class LinkRegistryError(Exception):
    """A record type was registered twice, or outside its module."""


@dataclass(frozen=True)
class LinkTarget:
    record_type: str
    reads: RecordCheck
    changes: RecordCheck

    @property
    def module_id(self) -> str:
        return self.record_type.partition(".")[0]


@dataclass
class LinkRegistry:
    targets: dict[str, LinkTarget] = field(default_factory=dict)

    def add_targets(self, module_id: str, *targets: LinkTarget) -> None:
        for target in targets:
            if target.module_id != module_id:
                msg = f"{target.record_type!r} is outside module {module_id!r}"
                raise LinkRegistryError(msg)
            if target.record_type in self.targets:
                msg = f"{target.record_type!r} is already registered"
                raise LinkRegistryError(msg)
            self.targets[target.record_type] = target
