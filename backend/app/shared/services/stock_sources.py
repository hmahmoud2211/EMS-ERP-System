"""The records that stock can be kept for (D-163), such as a project or a work order.

`inventory` is under the modules that need its stock, so it doesn't know them. Each declares its
types of records:

    registry.stock_sources.add_sources("projects", StockSource("projects.project", takes_stock))

`uses` says whether the caller may take stock for the record with this id, in their active
organization. It answers False for one that they may not see, or that is over.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.core.permissions import Caller

type SourceCheck = Callable[[AsyncSession, Caller, uuid.UUID], Awaitable[bool]]


class SourceRegistryError(Exception):
    """A source was registered twice, or outside its module."""


@dataclass(frozen=True)
class StockSource:
    record_type: str
    uses: SourceCheck

    @property
    def module_id(self) -> str:
        return self.record_type.partition(".")[0]


@dataclass
class SourceRegistry:
    sources: dict[str, StockSource] = field(default_factory=dict)

    def add_sources(self, module_id: str, *sources: StockSource) -> None:
        for source in sources:
            if source.module_id != module_id:
                msg = f"{source.record_type!r} is outside module {module_id!r}"
                raise SourceRegistryError(msg)
            if source.record_type in self.sources:
                msg = f"{source.record_type!r} is already registered"
                raise SourceRegistryError(msg)
            self.sources[source.record_type] = source
