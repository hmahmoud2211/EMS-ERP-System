"""The audit trail's tables (DATABASE_SCHEMA §6, SECURITY §13, §14, D-024, D-073).

They belong to the kernel, because every module writes to them through
`app/shared/services/audit`; the `audit` module reads them.

- `audit_events` is append-only: a trigger refuses updates and deletes, and the application role
  may only insert and select. Each organization has its own SHA-256 hash chain, and deployment-level
  events (accounts, group-wide roles) share one more, `DEPLOYMENT_CHAIN`.
- `audit_chain_heads` holds each chain's last link. Adding an event locks its row.
- `security_events` feeds alerting. Each row points at the audit event that records it, and only
  `alerted_at` may change afterwards.

Ids have no foreign keys, so the history neither blocks nor follows changes to other tables.
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any, Final

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.base import Base
from app.shared.models.columns import enum_check

# The chain of events that belong to no organization.
DEPLOYMENT_CHAIN: Final = uuid.UUID(int=0)
# The entity type of user accounts. Account events are deployment-level, and the viewers show them
# to the organizations the account belongs to.
ACCOUNT_ENTITY: Final = "users.user"
HASH_BYTES: Final = 32


class ActorType(StrEnum):
    USER = "user"
    # A request with nobody signed in, such as a failed sign-in or a password reset.
    ANONYMOUS = "anonymous"
    # Outside any request: migrations, commands, background jobs.
    SYSTEM = "system"


class SecuritySeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityEventType(StrEnum):
    TOKEN_REUSE = "token_reuse"  # noqa: S105  # An event type, not a credential.
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"
    ACCOUNT_SUSPENDED = "account_suspended"
    ACCOUNT_REACTIVATED = "account_reactivated"
    SESSIONS_REVOKED = "sessions_revoked"
    PASSWORD_CHANGED = "password_changed"  # noqa: S105
    PASSWORD_RESET = "password_reset"  # noqa: S105
    MFA_ENABLED = "mfa_enabled"
    MFA_DISABLED = "mfa_disabled"
    MFA_RESET = "mfa_reset"
    MFA_RECOVERY_CODES_REGENERATED = "mfa_recovery_codes_regenerated"
    MFA_RECOVERY_CODE_USED = "mfa_recovery_code_used"
    ROLE_CHANGED = "role_changed"
    ROLE_ASSIGNED = "role_assigned"
    ROLE_REVOKED = "role_revoked"
    HASH_CHAIN_BREAK = "hash_chain_break"
    # An upload that isn't what it claims, or may not be uploaded (SECURITY §11).
    FILE_REJECTED = "file_rejected"
    MALWARE_DETECTED = "malware_detected"


def _hash_column(name: str) -> CheckConstraint:
    return CheckConstraint(f"octet_length({name}) = {HASH_BYTES}", name=f"{name}_sha256")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    chain_id: Mapped[uuid.UUID]
    chain_seq: Mapped[int] = mapped_column(BigInteger)
    occurred_at: Mapped[datetime]
    # Null for deployment-level events, which go to `DEPLOYMENT_CHAIN`.
    organization_id: Mapped[uuid.UUID | None]
    actor_user_id: Mapped[uuid.UUID | None]
    actor_type: Mapped[str] = mapped_column(String(20))
    # `<module>.<entity>.<verb>`, e.g. `organizations.branch.updated`, or `security.<event type>`.
    action: Mapped[str] = mapped_column(String(100))
    entity_type: Mapped[str | None] = mapped_column(String(100))
    entity_id: Mapped[uuid.UUID | None]
    request_id: Mapped[str | None] = mapped_column(String(64))
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(String(300))
    # `{"before": {...}, "after": {...}}`, with restricted fields as "[REDACTED]".
    changes: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    prev_hash: Mapped[bytes] = mapped_column(LargeBinary)
    hash: Mapped[bytes] = mapped_column(LargeBinary)

    __table_args__ = (
        UniqueConstraint("chain_id", "chain_seq"),
        Index(None, "organization_id", "occurred_at"),
        Index(None, "entity_type", "entity_id", "occurred_at"),
        Index(None, "actor_user_id", "occurred_at"),
        CheckConstraint("chain_seq > 0", name="chain_seq_positive"),
        CheckConstraint(r"action ~ '^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$'", name="action_format"),
        enum_check("actor_type", ActorType),
        _hash_column("prev_hash"),
        _hash_column("hash"),
    )


class AuditChainHead(Base):
    __tablename__ = "audit_chain_heads"

    # An organization id, or `DEPLOYMENT_CHAIN`.
    chain_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    last_seq: Mapped[int] = mapped_column(BigInteger)
    last_hash: Mapped[bytes] = mapped_column(LargeBinary)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        CheckConstraint("last_seq >= 0", name="last_seq_not_negative"),
        _hash_column("last_hash"),
    )


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    occurred_at: Mapped[datetime]
    organization_id: Mapped[uuid.UUID | None]
    # Whose account the event concerns.
    user_id: Mapped[uuid.UUID | None]
    event_type: Mapped[str] = mapped_column(String(50))
    severity: Mapped[str] = mapped_column(String(10))
    ip_address: Mapped[str | None] = mapped_column(INET)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    audit_event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(AuditEvent.id))
    # Set once the alert went out (notifications, Phase 2).
    alerted_at: Mapped[datetime | None]

    __table_args__ = (
        Index(None, "organization_id", "occurred_at"),
        Index(None, "user_id", "occurred_at"),
        Index(None, "audit_event_id"),
        enum_check("event_type", SecurityEventType),
        enum_check("severity", SecuritySeverity),
    )
