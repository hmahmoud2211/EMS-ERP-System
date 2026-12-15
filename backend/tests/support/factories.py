"""Test-data factories. Every value they produce is synthetic (Rule §24)."""

import itertools
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.models import QueryItem


class Factory[ModelT]:
    """Builds and persists records. Subclasses set `model` and implement `defaults`."""

    model: ClassVar[type[Any]]

    def __init__(self) -> None:
        self._sequence = itertools.count(1)

    def defaults(self, sequence: int) -> dict[str, Any]:
        raise NotImplementedError

    def build(self, **overrides: Any) -> ModelT:
        instance: ModelT = self.model(**(self.defaults(next(self._sequence)) | overrides))
        return instance

    async def create(self, session: AsyncSession, **overrides: Any) -> ModelT:
        instance = self.build(**overrides)
        session.add(instance)
        await session.flush()
        return instance

    async def create_batch(
        self, session: AsyncSession, count: int, **overrides: Any
    ) -> list[ModelT]:
        return [await self.create(session, **overrides) for _ in range(count)]


class QueryItemFactory(Factory[QueryItem]):
    model = QueryItem

    def defaults(self, sequence: int) -> dict[str, Any]:
        """Values repeat on purpose, so sorts and filters meet ties and nulls."""
        return {
            "name": f"Synthetic item {sequence:03d}",
            "category": ("alpha", "beta", "gamma")[sequence % 3],
            "priority": sequence % 4,
            "amount": Decimal(sequence % 5) * Decimal("10.5000"),
            "due_on": None
            if sequence % 4 == 0
            else date(2027, 1, 1) + timedelta(days=sequence % 6),
            "is_active": sequence % 2 == 0,
            "tags": [["red"], ["red", "blue"], []][sequence % 3],
        }
