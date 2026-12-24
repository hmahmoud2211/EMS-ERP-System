"""The records that stock can be kept for (D-163), or that something can be purchased for (D-167),
such as a project or a work order.

`inventory` and `procurement` are under the modules that need them, so they don't know them. Each
of those declares its types of records:

    registry.stock_sources.add_sources("projects", StockSource("projects.project", takes_stock))
    registry.purchase_sources.add_sources(
        "projects", PurchaseSource("projects.project", asks_for_purchases, budget=project_budget)
    )

`uses` says whether the caller may do so for the record with this id, in their active organization.
It answers False for one that they may not see, or that is over. `budget` is the record's budget
provider (BUSINESS_WORKFLOWS B2).
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

if TYPE_CHECKING:
    from app.core.permissions import Caller
    from app.shared.services.configuration import Configuration

type SourceCheck = Callable[[AsyncSession, Caller, uuid.UUID], Awaitable[bool]]


class SourceRegistryError(Exception):
    """A source was registered twice, or outside its module."""


@dataclass(frozen=True)
class RecordSource:
    record_type: str
    uses: SourceCheck

    @property
    def module_id(self) -> str:
        return self.record_type.partition(".")[0]


@dataclass(frozen=True)
class StockSource(RecordSource):
    """What stock is kept for."""


class BudgetStanding(StrEnum):
    WITHIN_BUDGET = "within_budget"
    OVER_BUDGET = "over_budget"


@dataclass(frozen=True, slots=True)
class BudgetQuestion:
    """Whether what a record's budget has left covers an amount. The provider leaves out what it
    already counts for the same request."""

    organization_id: uuid.UUID
    source_id: uuid.UUID
    request_id: uuid.UUID
    amount: Decimal
    currency_code: str


# None: the record has no budget, or it can't be compared with the amount.
type BudgetProvider = Callable[[AsyncSession, BudgetQuestion], Awaitable[BudgetStanding | None]]


@dataclass(frozen=True)
class PurchaseSource(RecordSource):
    """What something is purchased for."""

    budget: BudgetProvider | None = None


@dataclass
class SourceRegistry[SourceT: RecordSource]:
    sources: dict[str, SourceT] = field(default_factory=dict)

    def add_sources(self, module_id: str, *sources: SourceT) -> None:
        for source in sources:
            if source.module_id != module_id:
                msg = f"{source.record_type!r} is outside module {module_id!r}"
                raise SourceRegistryError(msg)
            if source.record_type in self.sources:
                msg = f"{source.record_type!r} is already registered"
                raise SourceRegistryError(msg)
            self.sources[source.record_type] = source

    def find(self, record_type: str, configuration: Configuration) -> SourceT | None:
        """A module that is off has no records to name."""
        source = self.sources.get(record_type)
        if source is None or not configuration.module_enabled(source.module_id):
            return None
        return source

    async def allows(
        self,
        session: AsyncSession,
        caller: Caller,
        configuration: Configuration,
        record_type: str,
        record_id: uuid.UUID,
    ) -> bool:
        """Whether the caller may name the record."""
        source = self.find(record_type, configuration)
        return source is not None and await source.uses(session, caller, record_id)
