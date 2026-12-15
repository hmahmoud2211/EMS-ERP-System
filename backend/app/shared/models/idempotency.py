"""Completed requests kept for `Idempotency-Key` replays (API_CONVENTIONS §9, D-030, D-087).

A row exists only for a request that succeeded (2xx). It is written in the same transaction as the
request's own changes, so a key is either fully used (changes and response) or not used at all.
Requests that run at the same time with the same key are kept apart by an advisory lock, not by
rows. Rows expire after 24 hours; the beat schedule deletes them.

The user id has no foreign key, like the audit trail: a key never blocks a change to an account.
"""

import uuid
from datetime import datetime
from typing import Any, Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    LargeBinary,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.base import Base, UuidPrimaryKeyMixin

REQUEST_HASH_BYTES: Final = 32


class IdempotencyKey(UuidPrimaryKeyMixin, Base):
    __tablename__ = "idempotency_keys"

    user_id: Mapped[uuid.UUID]
    # The method and route template, e.g. `POST /api/v1/employees/{employee_id}/actions/suspend`.
    endpoint: Mapped[str] = mapped_column(String(200))
    key: Mapped[uuid.UUID]
    # SHA-256 of the request: method, path, query, organization header, and body (D-087).
    request_hash: Mapped[bytes] = mapped_column(LargeBinary)
    response_status: Mapped[int] = mapped_column(SmallInteger)
    # The JSON body; null for an empty one, such as a 204.
    response_body: Mapped[Any | None] = mapped_column(JSONB(none_as_null=True))
    # The response headers a replay repeats, such as `Location`.
    response_headers: Mapped[dict[str, str]] = mapped_column(JSONB, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]

    __table_args__ = (
        UniqueConstraint("user_id", "endpoint", "key"),
        Index(None, "expires_at"),
        CheckConstraint(
            f"octet_length(request_hash) = {REQUEST_HASH_BYTES}", name="request_hash_sha256"
        ),
        CheckConstraint("response_status BETWEEN 200 AND 299", name="response_status_success"),
        CheckConstraint("expires_at > created_at", name="expires_after_creation"),
    )
