"""The hash chains detect tampering (SECURITY §13, D-024).

Only the owner role can change the trail, and only with the append-only trigger switched off.
These tests do that inside a transaction that is rolled back, then check that verification
reports the first broken link.
"""

import uuid
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.audit.chain import GENESIS, HASHED_FIELDS, canonical, link, verify_chain
from tests.shared.audit.conftest import chain_events, new_item

FIELDS: Mapping[str, Any] = {
    "id": uuid.UUID("01930000-0000-7000-8000-000000000001"),
    "chain_id": uuid.UUID("01930000-0000-7000-8000-000000000002"),
    "chain_seq": 1,
    "occurred_at": datetime(2027, 1, 1, tzinfo=UTC),
    "organization_id": uuid.UUID("01930000-0000-7000-8000-000000000002"),
    "actor_user_id": None,
    "actor_type": "system",
    "action": "fixtures.audited_item.created",
    "entity_type": "fixtures.audited_item",
    "entity_id": uuid.UUID("01930000-0000-7000-8000-000000000003"),
    "request_id": None,
    "ip_address": None,
    "user_agent": None,
    "changes": {"after": {"name": "Synthetic"}},
    "details": None,
}


def test_the_encoding_is_canonical() -> None:
    """Key order doesn't matter, and the text is compact, sorted JSON."""
    shuffled = dict(reversed(list(FIELDS.items())))
    assert canonical(shuffled) == canonical(FIELDS)
    assert canonical(FIELDS).startswith(b'{"action":"fixtures.audited_item.created","actor_type"')


@pytest.mark.parametrize("name", HASHED_FIELDS)
def test_every_field_is_in_the_hash(name: str) -> None:
    changed = dict(FIELDS) | {name: "tampered"}
    assert link(GENESIS, changed) != link(GENESIS, FIELDS)


def test_the_link_depends_on_the_previous_hash() -> None:
    assert link(GENESIS, FIELDS) != link(b"\x01" * 32, FIELDS)


async def _row(session: AsyncSession, chain_id: uuid.UUID, seq: int) -> dict[str, Any]:
    statement = text("SELECT * FROM audit_events WHERE chain_id = :chain AND chain_seq = :seq")
    result = await session.execute(statement, {"chain": chain_id, "seq": seq})
    return dict(result.mappings().one())


async def _rehash_second(session: AsyncSession, chain_id: uuid.UUID) -> None:
    """Forges the second event and recomputes its own hash: the third no longer links to it."""
    row = await _row(session, chain_id, 2)
    row["changes"] = {"after": {"name": "Forged"}}
    forged = link(row["prev_hash"], row)
    await session.execute(
        text("UPDATE audit_events SET changes = :changes, hash = :hash WHERE id = :id"),
        {"changes": '{"after": {"name": "Forged"}}', "hash": forged, "id": row["id"]},
    )


TAMPERING: dict[str, tuple[str | Callable[..., Any], int]] = {
    "changed": (
        "UPDATE audit_events SET changes = '{\"after\": {}}' "
        "WHERE chain_id = :chain AND chain_seq = 2",
        2,
    ),
    "actor": (
        "UPDATE audit_events SET actor_type = 'user', actor_user_id = gen_random_uuid() "
        "WHERE chain_id = :chain AND chain_seq = 2",
        2,
    ),
    "removed": ("DELETE FROM audit_events WHERE chain_id = :chain AND chain_seq = 2", 2),
    "renumbered": (
        "UPDATE audit_events SET chain_seq = 4 WHERE chain_id = :chain AND chain_seq = 3",
        3,
    ),
    "cut short": ("DELETE FROM audit_events WHERE chain_id = :chain AND chain_seq = 3", 3),
    # Every event links, but the head no longer agrees: the chain ends in doubt after the third.
    "head moved": ("UPDATE audit_chain_heads SET last_seq = 2 WHERE chain_id = :chain", 4),
    "rehashed": (_rehash_second, 3),
}


@pytest.mark.parametrize("tampering", TAMPERING, ids=str)
async def test_verification_finds_the_first_broken_link(
    owner_session: AsyncSession, organization_id: uuid.UUID, tampering: str
) -> None:
    for name in ("First", "Second", "Third"):
        owner_session.add(new_item(organization_id, name=name))
        await owner_session.commit()
    assert (await verify_chain(owner_session, organization_id)).intact

    await owner_session.execute(
        text("ALTER TABLE audit_events DISABLE TRIGGER audit_events_append_only")
    )
    change, broken_at = TAMPERING[tampering]
    if callable(change):
        await change(owner_session, organization_id)
    else:
        await owner_session.execute(text(change), {"chain": organization_id})

    check = await verify_chain(owner_session, organization_id)
    assert (check.intact, check.broken_at) == (False, broken_at)
    assert check.events == broken_at - 1


async def test_an_event_written_meanwhile_is_no_break(
    owner_session: AsyncSession, organization_id: uuid.UUID, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner_session.add(new_item(organization_id, name="First"))
    await owner_session.commit()
    stream = owner_session.stream

    async def after_another_event(statement: Any) -> Any:
        owner_session.add(new_item(organization_id, name="Second"))
        await owner_session.commit()
        return await stream(statement)

    monkeypatch.setattr(owner_session, "stream", after_another_event)
    check = await verify_chain(owner_session, organization_id)
    assert (check.intact, check.events) == (True, 2)


async def test_a_chain_emptied_of_its_events_is_broken(
    owner_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    owner_session.add(new_item(organization_id, name="First"))
    await owner_session.commit()
    await owner_session.execute(
        text("ALTER TABLE audit_events DISABLE TRIGGER audit_events_append_only")
    )
    await owner_session.execute(
        text("DELETE FROM audit_events WHERE chain_id = :chain"), {"chain": organization_id}
    )
    check = await verify_chain(owner_session, organization_id)
    assert (check.intact, check.broken_at) == (False, 1)


async def test_an_empty_chain_is_intact(owner_session: AsyncSession) -> None:
    check = await verify_chain(owner_session, uuid.uuid7())
    assert (check.intact, check.events) == (True, 0)


async def test_events_read_back_hash_as_they_were_written(
    owner_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    """Addresses, decimals, times, and nested JSON survive the database unchanged."""
    owner_session.add(new_item(organization_id, name="Ünïcödé ✓ اختبار"))
    await owner_session.commit()
    (event,) = await chain_events(owner_session, organization_id)
    row = await _row(owner_session, organization_id, 1)
    assert link(GENESIS, row) == event.hash
