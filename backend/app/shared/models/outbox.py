"""The transactional outbox (ARCHITECTURE §6.4, DATABASE_SCHEMA §8, D-087).

A service records an event in the same transaction as the change it describes
(`app.shared.services.outbox.emit`), so the event exists exactly when the change does. The
dispatcher worker hands each pending event to the handlers registered for its type, at least once,
and marks it dispatched. A handler that keeps failing leaves the event `failed` for an operator.

Payloads carry ids and the few facts a handler needs, never restricted data (SECURITY §11). Ids
have no foreign keys, like the audit trail: an event neither blocks nor follows the rows it names.
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import CheckConstraint, Index, Integer, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.base import Base, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check


class OutboxStatus(StrEnum):
    PENDING = "pending"
    DISPATCHED = "dispatched"
    # Gave up after the last attempt; waits for an operator.
    FAILED = "failed"


class OutboxEvent(UuidPrimaryKeyMixin, Base):
    __tablename__ = "outbox_events"

    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # Null for deployment-level events, such as a change to a user account.
    organization_id: Mapped[uuid.UUID | None]
    # `<module>.<aggregate>.<past-tense verb>`, e.g. `employees.employee.suspended`.
    event_type: Mapped[str] = mapped_column(String(100))
    aggregate_type: Mapped[str] = mapped_column(String(100))
    aggregate_id: Mapped[uuid.UUID]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # The request that emitted the event, so the handlers' audit events trace back to it.
    request_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), server_default=OutboxStatus.PENDING.value)
    attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    # Not dispatched before this time: a retry waits out its backoff.
    available_at: Mapped[datetime] = mapped_column(server_default=func.now())
    dispatched_at: Mapped[datetime | None]
    # The exception's type only, never its message, which could carry data.
    last_error: Mapped[str | None] = mapped_column(String(200))

    __table_args__ = (
        # The dispatcher's queue, and the cleanup's: each covers one status only.
        Index(None, "available_at", postgresql_where=text("status = 'pending'")),
        Index(None, "dispatched_at", postgresql_where=text("status = 'dispatched'")),
        CheckConstraint(
            r"event_type ~ '^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$'", name="event_type_format"
        ),
        CheckConstraint("attempts >= 0", name="attempts_not_negative"),
        CheckConstraint(
            "(status = 'dispatched') = (dispatched_at IS NOT NULL)", name="dispatched_at_status"
        ),
        enum_check("status", OutboxStatus),
    )
