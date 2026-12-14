"""Schemas of the audit viewers (`audit.*`, SECURITY §13, §14). The records are read-only."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BeforeValidator

from app.modules.auth.interface import LoginEventType
from app.shared.models.audit import ActorType, SecurityEventType, SecuritySeverity
from app.shared.schemas.base import ResponseSchema


def _text(value: Any) -> Any:
    return None if value is None else str(value)


def _hex(value: Any) -> Any:
    return value.hex() if isinstance(value, bytes) else value


# The database returns addresses as `ipaddress` objects and hashes as bytes.
IpAddress = Annotated[str | None, BeforeValidator(_text)]
HexDigest = Annotated[str, BeforeValidator(_hex)]


class AuditEventListItem(ResponseSchema):
    id: uuid.UUID
    occurred_at: datetime
    # Null for deployment-level events, such as changes to accounts and group-wide roles.
    organization_id: uuid.UUID | None
    actor_user_id: uuid.UUID | None
    actor_type: ActorType
    # `<entity_type>.created`, `.updated`, `.deleted`, or `security.<event type>`.
    action: str
    entity_type: str | None
    entity_id: uuid.UUID | None
    request_id: str | None


class AuditEventRead(AuditEventListItem):
    """One event, with what changed: `after` for a new record, `before` for a deleted one, and
    the changed fields only, before and after, for an update. Secrets show as "[REDACTED]"."""

    ip_address: IpAddress
    user_agent: str | None
    changes: dict[str, Any] | None
    details: dict[str, Any] | None
    chain_id: uuid.UUID
    chain_seq: int
    # SHA-256 links of the organization's hash chain, in hexadecimal.
    prev_hash: HexDigest
    hash: HexDigest


class ChainCheckRead(ResponseSchema):
    chain_id: uuid.UUID
    # Null for the deployment chain.
    organization_id: uuid.UUID | None
    events: int
    intact: bool
    # The sequence number of the first event that doesn't link, when the chain is broken.
    broken_at: int | None


class ChainVerification(ResponseSchema):
    intact: bool
    chains: list[ChainCheckRead]


class SecurityEventRead(ResponseSchema):
    id: uuid.UUID
    occurred_at: datetime
    organization_id: uuid.UUID | None
    # Whose account it concerns.
    user_id: uuid.UUID | None
    event_type: SecurityEventType
    severity: SecuritySeverity
    ip_address: IpAddress
    details: dict[str, Any] | None
    audit_event_id: uuid.UUID
    alerted_at: datetime | None


class LoginEventRead(ResponseSchema):
    id: uuid.UUID
    occurred_at: datetime
    # Null when the identifier matched no account.
    user_id: uuid.UUID | None
    session_id: uuid.UUID | None
    identifier_masked: str | None
    event_type: LoginEventType
    failure_reason: str | None
    ip_address: IpAddress
    user_agent: str | None
    device_id: uuid.UUID | None
