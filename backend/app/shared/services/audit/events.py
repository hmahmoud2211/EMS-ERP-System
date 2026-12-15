"""Collecting audit and security events in a session until it commits (D-073).

- Data changes are captured after every flush, from the models that declare an `AuditPolicy`.
- Services add what isn't a data change with `record_event` and `record_security_event`.

The events wait in the session, tagged with the transaction they belong to. A rolled-back savepoint
drops its events with its changes, and the commit writes the rest (`writer.py`).
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, SessionTransaction, UOWTransaction

from app.core.request_context import client_ip_var, request_id_var, user_agent_var, user_id_var
from app.shared.models.audit import (
    ACCOUNT_ENTITY,
    DEPLOYMENT_CHAIN,
    ActorType,
    SecurityEventType,
    SecuritySeverity,
)
from app.shared.models.audited import AuditPolicy
from app.shared.services.audit.values import Changes, changes_of, jsonable

PENDING: Final = "audit.pending"

SEVERITY: Final = {
    SecurityEventType.TOKEN_REUSE: SecuritySeverity.HIGH,
    SecurityEventType.HASH_CHAIN_BREAK: SecuritySeverity.CRITICAL,
    SecurityEventType.MALWARE_DETECTED: SecuritySeverity.HIGH,
    SecurityEventType.FILE_REJECTED: SecuritySeverity.WARNING,
    SecurityEventType.ACCOUNT_LOCKED: SecuritySeverity.WARNING,
    SecurityEventType.ACCOUNT_SUSPENDED: SecuritySeverity.WARNING,
    SecurityEventType.MFA_DISABLED: SecuritySeverity.WARNING,
    SecurityEventType.MFA_RESET: SecuritySeverity.WARNING,
    SecurityEventType.MFA_RECOVERY_CODE_USED: SecuritySeverity.WARNING,
    SecurityEventType.ROLE_CHANGED: SecuritySeverity.WARNING,
    SecurityEventType.ROLE_ASSIGNED: SecuritySeverity.WARNING,
    SecurityEventType.ROLE_REVOKED: SecuritySeverity.WARNING,
}


@dataclass(frozen=True)
class SecurityRecord:
    event_type: SecurityEventType
    severity: SecuritySeverity
    user_id: uuid.UUID | None


@dataclass
class PendingEvent:
    """An audit event waiting for the commit. The writer adds its place in the chain."""

    action: str
    organization_id: uuid.UUID | None
    entity_type: str | None = None
    entity_id: uuid.UUID | None = None
    changes: Changes | None = None
    details: dict[str, Any] | None = None
    security: SecurityRecord | None = None
    id: uuid.UUID = field(default_factory=uuid.uuid7)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    actor_user_id: uuid.UUID | None = field(default_factory=lambda: _context_uuid(user_id_var))
    actor_type: ActorType = field(init=False)
    request_id: str | None = field(default_factory=request_id_var.get)
    ip_address: str | None = field(default_factory=client_ip_var.get)
    user_agent: str | None = field(default_factory=user_agent_var.get)
    # The transaction whose rollback would undo the event. Not stored.
    owner: SessionTransaction | None = None

    def __post_init__(self) -> None:
        if self.actor_user_id is not None:
            self.actor_type = ActorType.USER
        elif self.request_id is not None:
            self.actor_type = ActorType.ANONYMOUS
        else:
            self.actor_type = ActorType.SYSTEM

    @property
    def chain_id(self) -> uuid.UUID:
        return self.organization_id or DEPLOYMENT_CHAIN


def _context_uuid(variable: Any) -> uuid.UUID | None:
    value = variable.get()
    return uuid.UUID(value) if value else None


def _add(session: Session, event: PendingEvent) -> None:
    # An event belongs to a transaction, so a rollback drops it: start one if none has begun.
    owner = session.get_nested_transaction() or session.get_transaction() or session.begin()
    event.owner = owner
    session.info.setdefault(PENDING, []).append(event)


def record_event(
    session: AsyncSession,
    action: str,
    *,
    organization_id: uuid.UUID | None,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """An audit event that isn't a data change, written when the session commits."""
    event = PendingEvent(
        action,
        organization_id,
        entity_type,
        entity_id,
        details=jsonable(details) if details else None,
    )
    _add(session.sync_session, event)


def record_security_event(
    session: AsyncSession,
    event_type: SecurityEventType,
    *,
    user_id: uuid.UUID | None,
    organization_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """A security event about `user_id`'s account, with the audit event that records it.

    Both are written when the session commits; nothing is written if it rolls back. Details are
    for investigators: never secrets, tokens, or passwords.
    """
    severity = SEVERITY.get(event_type, SecuritySeverity.INFO)
    event = PendingEvent(
        f"security.{event_type.value}",
        organization_id,
        ACCOUNT_ENTITY if user_id else None,
        user_id,
        details=jsonable(details) if details else None,
        security=SecurityRecord(event_type, severity, user_id),
    )
    _add(session.sync_session, event)


def _organization_of(session: Session, instance: object, policy: AuditPolicy) -> uuid.UUID | None:
    if policy.organization is None:
        return None
    if callable(policy.organization):
        return policy.organization(session, instance)
    value: uuid.UUID | None = getattr(instance, policy.organization)
    return value


def _deleted(flush: UOWTransaction) -> list[object]:
    """What the flush deleted: records deleted explicitly, and the orphans of a delete-orphan
    cascade, such as a grant removed from its role, which `session.deleted` doesn't list."""
    states = flush.states.items()
    deleted = (state.obj() for state, (gone, listonly) in states if gone and not listonly)
    return [instance for instance in deleted if instance is not None]


def capture_changes(session: Session, flush: UOWTransaction) -> None:
    """`after_flush`: one pending event per inserted, updated, or deleted audited record."""
    deleted = _deleted(flush)
    deleted_ids = {id(instance) for instance in deleted}
    updated = [instance for instance in session.dirty if id(instance) not in deleted_ids]
    for verb, instances in (("created", session.new), ("updated", updated), ("deleted", deleted)):
        for instance in instances:
            policy: AuditPolicy | None = getattr(type(instance), "__audit__", None)
            if policy is None:
                continue
            changes = changes_of(instance, verb, policy)
            if changes is None:
                continue
            event = PendingEvent(
                f"{policy.entity_type}.{verb}",
                _organization_of(session, instance, policy),
                policy.entity_type,
                getattr(instance, policy.entity_id),
                changes,
            )
            _add(session, event)
