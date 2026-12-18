"""The registry of records that documents are linked to (D-125)."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.shared.services.linked_records import LinkRegistry, LinkRegistryError, LinkTarget


async def _anyone(_: AsyncSession, __: Caller, ___: uuid.UUID) -> bool:
    return True


def test_a_module_registers_its_own_record_types_once() -> None:
    registry = LinkRegistry()
    customer = LinkTarget("crm.customer", _anyone, _anyone)
    registry.add_targets("crm", customer)
    assert registry.targets == {"crm.customer": customer}
    assert customer.module_id == "crm"
    with pytest.raises(LinkRegistryError, match="already registered"):
        registry.add_targets("crm", LinkTarget("crm.customer", _anyone, _anyone))
    with pytest.raises(LinkRegistryError, match="outside module"):
        registry.add_targets("sales", LinkTarget("crm.lead", _anyone, _anyone))
