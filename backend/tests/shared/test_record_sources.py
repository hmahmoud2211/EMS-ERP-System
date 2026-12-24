"""The registry of records that stock can be kept, or something purchased, for (D-163, D-167)."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.shared.services.record_sources import SourceRegistry, SourceRegistryError, StockSource


async def uses(_: AsyncSession, __: Caller, ___: uuid.UUID) -> bool:
    return True


def test_a_module_declares_its_own_records_once() -> None:
    registry = SourceRegistry[StockSource]()
    source = StockSource("synthetic.job", uses)
    registry.add_sources("synthetic", source)
    assert registry.sources == {"synthetic.job": source}
    with pytest.raises(SourceRegistryError, match="already"):
        registry.add_sources("synthetic", source)
    with pytest.raises(SourceRegistryError, match="outside"):
        registry.add_sources("another", source)
