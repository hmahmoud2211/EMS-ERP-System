"""Capturing changes to audited records (SECURITY §13, D-073).

An event records who acted, from where, and what changed, and it is written with the commit of
the change it describes: changes that roll back leave no event.
"""

import logging
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.request_context import client_ip_var, request_id_var, user_agent_var, user_id_var
from app.shared.models.audit import (
    ACCOUNT_ENTITY,
    DEPLOYMENT_CHAIN,
    AuditEvent,
    SecurityEvent,
    SecurityEventType,
)
from app.shared.models.audited import REDACTED
from app.shared.services.audit import record_event, record_security_event
from app.shared.services.audit.chain import GENESIS, verify_chain
from tests.shared.audit.conftest import chain_events, new_item

ACTION = "fixtures.audited_item"


async def test_a_new_record_is_one_event_with_its_values(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    """Secrets show only as redacted, ignored columns and bookkeeping not at all."""
    item = new_item(organization_id)
    db_session.add(item)
    await db_session.commit()

    (event,) = await chain_events(db_session, organization_id)
    assert (event.action, event.entity_type, event.entity_id) == (
        f"{ACTION}.created",
        ACTION,
        item.id,
    )
    assert (event.organization_id, event.chain_seq, event.prev_hash) == (
        organization_id,
        1,
        GENESIS,
    )
    assert event.changes == {
        "after": {
            "organization_id": str(organization_id),
            "name": "Synthetic item",
            "amount": "10.5000",
            "note": REDACTED,
            "token_hash": REDACTED,
        }
    }


async def test_an_update_records_only_what_changed(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    item = new_item(organization_id)
    db_session.add(item)
    await db_session.commit()

    item.name = "Synthetic item, renamed"
    item.note = "Another synthetic note"
    item.amount = Decimal("10.5")  # The same amount, written differently.
    await db_session.commit()

    event = (await chain_events(db_session, organization_id))[-1]
    assert event.action == f"{ACTION}.updated"
    assert event.changes == {
        "before": {"name": "Synthetic item", "note": REDACTED},
        "after": {"name": "Synthetic item, renamed", "note": REDACTED},
    }


async def test_ignored_columns_and_unchanged_values_are_not_events(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    item = new_item(organization_id)
    db_session.add(item)
    await db_session.commit()

    item.views += 1
    item.name = "Synthetic item"
    await db_session.commit()

    assert len(await chain_events(db_session, organization_id)) == 1


async def test_a_deleted_record_keeps_its_last_values(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    item = new_item(organization_id, note=None)
    db_session.add(item)
    await db_session.commit()
    await db_session.delete(item)
    await db_session.commit()

    event = (await chain_events(db_session, organization_id))[-1]
    assert event.action == f"{ACTION}.deleted"
    assert event.changes is not None
    assert event.changes["before"]["name"] == "Synthetic item"
    assert event.changes["before"]["note"] is None  # A missing secret is not hidden.


async def test_a_rolled_back_savepoint_drops_only_its_own_events(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    kept, released = new_item(organization_id), new_item(organization_id, name="Released")
    db_session.add(kept)
    savepoint = await db_session.begin_nested()
    db_session.add(new_item(organization_id, name="Rolled back"))
    await db_session.flush()
    await savepoint.rollback()
    async with db_session.begin_nested():
        db_session.add(released)
    await db_session.commit()

    events = await chain_events(db_session, organization_id)
    assert [event.entity_id for event in events] == [kept.id, released.id]


async def test_a_rollback_writes_nothing(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    db_session.add(new_item(organization_id))
    await db_session.flush()
    record_event(db_session, "fixtures.exported", organization_id=organization_id)
    await db_session.rollback()
    item = new_item(organization_id)
    db_session.add(item)
    await db_session.commit()

    events = await chain_events(db_session, organization_id)
    assert [(event.entity_id, event.chain_seq) for event in events] == [(item.id, 1)]


async def test_commits_extend_the_chain_link_by_link(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    for name in ("First", "Second", "Third"):
        db_session.add(new_item(organization_id, name=name))
        await db_session.commit()

    events = await chain_events(db_session, organization_id)
    assert [event.chain_seq for event in events] == [1, 2, 3]
    assert [event.prev_hash for event in events] == [GENESIS, events[0].hash, events[1].hash]
    check = await verify_chain(db_session, organization_id)
    assert (check.intact, check.events) == (True, 3)


async def test_records_without_an_organization_are_in_the_deployment_chain(
    db_session: AsyncSession,
) -> None:
    item = new_item(None)
    db_session.add(item)
    await db_session.commit()

    statement = select(AuditEvent).where(AuditEvent.entity_id == item.id)
    event = (await db_session.execute(statement)).scalar_one()
    assert (event.chain_id, event.organization_id) == (DEPLOYMENT_CHAIN, None)


@pytest.fixture
def request_context() -> Iterator[uuid.UUID]:
    actor = uuid.uuid7()
    tokens = [
        (user_id_var, user_id_var.set(str(actor))),
        (request_id_var, request_id_var.set("synthetic-request-1")),
        (client_ip_var, client_ip_var.set("203.0.113.7")),
        (user_agent_var, user_agent_var.set("SyntheticAgent/1.0")),
    ]
    yield actor
    for variable, token in reversed(tokens):
        variable.reset(token)


async def test_an_event_names_the_actor_and_the_request(
    db_session: AsyncSession, organization_id: uuid.UUID, request_context: uuid.UUID
) -> None:
    db_session.add(new_item(organization_id))
    await db_session.commit()

    (event,) = await chain_events(db_session, organization_id)
    assert (event.actor_user_id, event.actor_type) == (request_context, "user")
    assert (event.request_id, str(event.ip_address), event.user_agent) == (
        "synthetic-request-1",
        "203.0.113.7",
        "SyntheticAgent/1.0",
    )


async def test_without_a_signed_in_user_the_actor_is_anonymous_or_the_system(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    db_session.add(new_item(organization_id))
    await db_session.commit()
    token = request_id_var.set("synthetic-request-2")
    try:
        db_session.add(new_item(organization_id))
        await db_session.commit()
    finally:
        request_id_var.reset(token)

    events = await chain_events(db_session, organization_id)
    assert [(event.actor_user_id, event.actor_type) for event in events] == [
        (None, "system"),
        (None, "anonymous"),
    ]


async def test_records_an_action_that_is_not_a_change(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    at = datetime(2027, 1, 2, 3, 4, 5, tzinfo=UTC)
    record_event(
        db_session,
        "fixtures.exported",
        organization_id=organization_id,
        details={"rows": 3, "at": at, "amount": Decimal("1.50")},
    )
    await db_session.commit()

    (event,) = await chain_events(db_session, organization_id)
    assert (event.action, event.entity_type, event.changes) == ("fixtures.exported", None, None)
    assert event.details == {"rows": 3, "at": "2027-01-02T03:04:05+00:00", "amount": "1.50"}


async def test_a_security_event_is_written_logged_and_linked(
    db_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    """Its audit event is in the trail, and the log carries no details."""
    user_id, session_id = uuid.uuid7(), uuid.uuid7()
    record_security_event(
        db_session,
        SecurityEventType.TOKEN_REUSE,
        user_id=user_id,
        details={"session_id": session_id},
    )
    with caplog.at_level(logging.INFO, logger="ems.security"):
        await db_session.commit()

    statement = select(SecurityEvent).where(SecurityEvent.user_id == user_id)
    security = (await db_session.execute(statement)).scalar_one()
    assert (security.event_type, security.severity) == ("token_reuse", "high")
    assert security.details == {"session_id": str(session_id)}
    event = await db_session.get(AuditEvent, security.audit_event_id)
    assert event is not None
    assert (event.action, event.entity_type, event.entity_id) == (
        "security.token_reuse",
        ACCOUNT_ENTITY,
        user_id,
    )
    assert event.chain_id == DEPLOYMENT_CHAIN
    (logged,) = caplog.records
    assert (logged.levelno, logged.getMessage()) == (logging.ERROR, "security event")
    assert vars(logged)["subject_user_id"] == str(user_id)
    assert str(session_id) not in str(vars(logged))


async def test_a_rolled_back_security_event_is_neither_written_nor_logged(
    db_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    user_id = uuid.uuid7()
    record_security_event(db_session, SecurityEventType.ACCOUNT_LOCKED, user_id=user_id)
    with caplog.at_level(logging.INFO, logger="ems.security"):
        await db_session.rollback()
        await db_session.commit()

    statement = select(SecurityEvent).where(SecurityEvent.user_id == user_id)
    assert (await db_session.execute(statement)).first() is None
    assert caplog.records == []


async def test_releasing_a_savepoint_writes_nothing_until_the_commit(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    """Only the commit locks a chain, once, in a fixed order of chains."""
    async with db_session.begin_nested():
        db_session.add(new_item(organization_id))
    assert await chain_events(db_session, organization_id) == []
    await db_session.commit()
    assert len(await chain_events(db_session, organization_id)) == 1


async def test_closing_a_session_forgets_its_events(
    db_session: AsyncSession, organization_id: uuid.UUID
) -> None:
    record_event(db_session, "fixtures.exported", organization_id=organization_id)
    await db_session.close()
    item = new_item(organization_id)
    db_session.add(item)
    await db_session.commit()

    events = await chain_events(db_session, organization_id)
    assert [event.entity_id for event in events] == [item.id]
