"""The trail is append-only (SECURITY §13, D-024).

The application role may only add and read audit events and login history: the database refuses
the rest by privilege. Even the owner, who has the privileges, is stopped by the triggers. Security
events accept one change, the time their alert went out.
"""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from tests.shared.audit.conftest import new_item

INSUFFICIENT_PRIVILEGE = "42501"
CHANGES = {
    "audit_events update": "UPDATE audit_events SET action = 'forged.action'",
    "audit_events delete": "DELETE FROM audit_events",
    "audit_events truncate": "TRUNCATE audit_events CASCADE",
    "login_events update": "UPDATE login_events SET event_type = 'logout'",
    "login_events delete": "DELETE FROM login_events",
    "login_events truncate": "TRUNCATE login_events",
    "security_events severity": "UPDATE security_events SET severity = 'info'",
    "security_events delete": "DELETE FROM security_events",
}


async def _seed(session: AsyncSession) -> None:
    """One row in each table: an audited change, a security event, and a sign-in."""
    user_id = uuid.uuid7()
    session.add(new_item(uuid.uuid7()))
    record_security_event(session, SecurityEventType.ACCOUNT_LOCKED, user_id=user_id)
    await session.execute(
        text("INSERT INTO login_events (id, event_type) VALUES (:id, 'login_failure')"),
        {"id": uuid.uuid7()},
    )
    await session.commit()


async def _refused(session: AsyncSession, statement: str) -> DBAPIError:
    with pytest.raises(DBAPIError) as caught:
        async with session.begin_nested():
            await session.execute(text(statement))
    return caught.value


@pytest.mark.parametrize("change", CHANGES, ids=str)
async def test_the_application_role_cannot_change_the_trail(
    db_session: AsyncSession, change: str
) -> None:
    await _seed(db_session)
    error = await _refused(db_session, CHANGES[change])
    assert getattr(error.orig, "sqlstate", None) == INSUFFICIENT_PRIVILEGE
    assert "permission denied" in str(error.orig)


@pytest.mark.parametrize("change", CHANGES, ids=str)
async def test_the_triggers_stop_even_the_owner(owner_session: AsyncSession, change: str) -> None:
    await _seed(owner_session)
    error = await _refused(owner_session, CHANGES[change])
    assert getattr(error.orig, "sqlstate", None) == INSUFFICIENT_PRIVILEGE
    assert "permission denied" not in str(error.orig)


async def test_a_security_event_records_when_its_alert_went_out(
    db_session: AsyncSession,
) -> None:
    await _seed(db_session)
    statement = text(
        "UPDATE security_events SET alerted_at = now() "
        "WHERE id = (SELECT id FROM security_events LIMIT 1) RETURNING alerted_at"
    )
    assert (await db_session.execute(statement)).scalar_one() is not None


async def test_chain_heads_are_never_deleted(db_session: AsyncSession) -> None:
    await _seed(db_session)
    error = await _refused(db_session, "DELETE FROM audit_chain_heads")
    assert getattr(error.orig, "sqlstate", None) == INSUFFICIENT_PRIVILEGE
