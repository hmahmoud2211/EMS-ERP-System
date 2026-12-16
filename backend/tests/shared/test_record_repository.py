"""The shared queries for one kind of record never leave the organization (Rule §16, D-100)."""

import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.repositories.records import RecordRepository
from tests.support.models import AuditedItem


async def _items(session: AsyncSession, organization_id: uuid.UUID, *names: str) -> list[uuid.UUID]:
    items = [
        AuditedItem(
            id=uuid.uuid7(), organization_id=organization_id, name=name, amount=Decimal("1.0000")
        )
        for name in names
    ]
    session.add_all(items)
    await session.commit()
    return [item.id for item in items]


async def test_every_query_stays_in_the_organization(db_session: AsyncSession) -> None:
    mine, theirs = uuid.uuid7(), uuid.uuid7()
    (b, a) = await _items(db_session, mine, "Synthetic B", "Synthetic A")
    (other,) = await _items(db_session, theirs, "Synthetic C")
    records = RecordRepository(db_session, AuditedItem, mine)

    assert [r.id for r in await records.all(order_by=(AuditedItem.name,))] == [a, b]
    assert [r.id for r in await records.all(AuditedItem.name == "Synthetic B")] == [b]
    assert await records.all(AuditedItem.name == "Synthetic C") == []
    assert set(await records.among([a, other])) == {a}
    assert await records.any(AuditedItem.name == "Synthetic A")
    assert not await records.any(AuditedItem.name == "Synthetic C")
    assert await records.get(other) is None
    found = await records.one(AuditedItem.name == "Synthetic A")
    assert found is not None
    assert found.id == a


async def test_the_values_are_fresh(db_session: AsyncSession) -> None:
    """A record the session read earlier, and somebody changed since, is read again."""
    organization_id = uuid.uuid7()
    (item_id,) = await _items(db_session, organization_id, "Synthetic before")
    records = RecordRepository(db_session, AuditedItem, organization_id)
    item = await records.get(item_id)
    assert item is not None
    table = AuditedItem.__table__
    change = table.update().where(table.c.id == item_id)  # type: ignore[attr-defined]
    await db_session.execute(change.values(name="Synthetic after"))
    await records.all()
    assert item.name == "Synthetic after"
