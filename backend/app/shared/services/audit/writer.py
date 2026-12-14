"""Writing the collected events when the session commits (D-073).

The writer runs in `before_commit`, inside the transaction it audits: the events commit with the
changes they describe, or not at all. Each organization has its own chain, and the deployment has
one for events that belong to no organization. A chain's head row is locked while its events are
appended, so concurrent commits extend a chain one after the other and never fork it. Chains are
locked in a fixed order, so two commits that touch the same chains cannot deadlock.

Only the outermost commit writes. Releasing a savepoint writes nothing: its events wait for the
commit, and a savepoint that rolls back drops its own. Commit with `session.commit()`, which
releases open savepoints first.
"""

import logging
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any, Final, cast

from sqlalchemy import Connection, Table, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, SessionTransaction

from app.shared.models.audit import AuditChainHead, AuditEvent, SecurityEvent, SecuritySeverity
from app.shared.services.audit.chain import GENESIS, link
from app.shared.services.audit.events import PENDING, PendingEvent, SecurityRecord

WRITTEN: Final = "audit.written"
LEVELS: Final = {
    SecuritySeverity.INFO: logging.INFO,
    SecuritySeverity.WARNING: logging.WARNING,
    SecuritySeverity.HIGH: logging.ERROR,
    SecuritySeverity.CRITICAL: logging.CRITICAL,
}

logger = logging.getLogger("ems.security")
_events = cast(Table, AuditEvent.__table__)
_heads = cast(Table, AuditChainHead.__table__)
_security = cast(Table, SecurityEvent.__table__)


def _fields(event: PendingEvent, seq: int) -> dict[str, Any]:
    return {
        "id": event.id,
        "chain_id": event.chain_id,
        "chain_seq": seq,
        "occurred_at": event.occurred_at,
        "organization_id": event.organization_id,
        "actor_user_id": event.actor_user_id,
        "actor_type": event.actor_type.value,
        "action": event.action,
        "entity_type": event.entity_type,
        "entity_id": event.entity_id,
        "request_id": event.request_id,
        "ip_address": event.ip_address,
        "user_agent": event.user_agent,
        "changes": event.changes,
        "details": event.details,
    }


def _append(connection: Connection, chain_id: uuid.UUID, events: list[PendingEvent]) -> None:
    now = datetime.now(UTC)
    first = {"chain_id": chain_id, "last_seq": 0, "last_hash": GENESIS, "updated_at": now}
    connection.execute(pg_insert(_heads).values(first).on_conflict_do_nothing())
    head = select(_heads.c.last_seq, _heads.c.last_hash).where(_heads.c.chain_id == chain_id)
    seq, prev_hash = connection.execute(head.with_for_update()).one()
    rows = []
    for event in events:
        seq += 1
        fields = _fields(event, seq)
        digest = link(prev_hash, fields)
        rows.append({**fields, "prev_hash": prev_hash, "hash": digest})
        prev_hash = digest
    connection.execute(insert(_events), rows)
    values = {"last_seq": seq, "last_hash": prev_hash, "updated_at": now}
    connection.execute(update(_heads).where(_heads.c.chain_id == chain_id).values(values))


def _security_row(event: PendingEvent, security: SecurityRecord) -> dict[str, Any]:
    return {
        "id": uuid.uuid7(),
        "occurred_at": event.occurred_at,
        "organization_id": event.organization_id,
        "user_id": security.user_id,
        "event_type": security.event_type.value,
        "severity": security.severity.value,
        "ip_address": event.ip_address,
        "details": event.details,
        "audit_event_id": event.id,
    }


def write_pending(session: Session) -> None:
    """`before_commit`: appends the session's events to their chains."""
    if session.in_nested_transaction():
        return
    session.flush()  # Captures the last changes before they are committed.
    events: list[PendingEvent] = session.info.pop(PENDING, [])
    if not events:
        return
    connection = session.connection()
    chains: defaultdict[uuid.UUID, list[PendingEvent]] = defaultdict(list)
    for event in events:
        chains[event.chain_id].append(event)
    for chain_id in sorted(chains):
        _append(connection, chain_id, chains[chain_id])
    security = [(event, event.security) for event in events if event.security is not None]
    if security:
        rows = [_security_row(event, record) for event, record in security]
        connection.execute(insert(_security), rows)
        session.info[WRITTEN] = security


def log_written(session: Session) -> None:
    """`after_commit`: reports the committed security events in the log, without their details."""
    if session.in_nested_transaction():
        return
    written: list[tuple[PendingEvent, SecurityRecord]] = session.info.pop(WRITTEN, [])
    for event, security in written:
        extra = {
            "event_type": security.event_type.value,
            "severity": security.severity.value,
            "subject_user_id": str(security.user_id) if security.user_id else None,
            "audit_event_id": str(event.id),
        }
        logger.log(LEVELS[security.severity], "security event", extra=extra)


def _within(owner: SessionTransaction | None, rolled_back: SessionTransaction) -> bool:
    while owner is not None:
        if owner is rolled_back:
            return True
        owner = owner.parent
    return False


def drop_rolled_back(session: Session, previous_transaction: SessionTransaction) -> None:
    """`after_soft_rollback`: forgets the events of the changes a rollback undid."""
    pending: list[PendingEvent] = session.info.get(PENDING, [])
    kept = [event for event in pending if not _within(event.owner, previous_transaction)]
    session.info[PENDING] = kept


def forget(session: Session, transaction: SessionTransaction) -> None:
    """`after_transaction_end`: nothing outlives the outermost transaction."""
    if transaction.parent is None:
        session.info.pop(PENDING, None)
        session.info.pop(WRITTEN, None)
