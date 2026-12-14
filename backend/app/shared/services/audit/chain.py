"""The audit hash chains (SECURITY §13, D-024): linking events and verifying a chain.

Each event's hash is `SHA-256(prev_hash ‖ canonical JSON of the event)`. The first event of a chain
links to 32 zero bytes. Changing, removing, or reordering any event, or cutting the end of a chain,
breaks every hash after it, and verification reports the first broken link.
"""

import hashlib
import json
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.audit import AuditChainHead, AuditEvent
from app.shared.services.audit.values import jsonable

GENESIS: Final = bytes(32)
# Every column but the hashes themselves, in the order they are hashed (sorted keys, really).
HASHED_FIELDS: Final = (
    "id",
    "chain_id",
    "chain_seq",
    "occurred_at",
    "organization_id",
    "actor_user_id",
    "actor_type",
    "action",
    "entity_type",
    "entity_id",
    "request_id",
    "ip_address",
    "user_agent",
    "changes",
    "details",
)
_BATCH: Final = 500


def canonical(fields: Mapping[Any, Any]) -> bytes:
    """The event as compact JSON with sorted keys: the same bytes for the same event."""
    data = {name: jsonable(fields[name]) for name in HASHED_FIELDS}
    text = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return text.encode()


def link(prev_hash: bytes, fields: Mapping[Any, Any]) -> bytes:
    return hashlib.sha256(prev_hash + canonical(fields)).digest()


@dataclass(frozen=True)
class ChainCheck:
    chain_id: uuid.UUID
    events: int
    # None if the chain is intact. Otherwise the first sequence number in doubt: an event that
    # doesn't link, a missing one, or, when every event links but the head disagrees, the one
    # after the last.
    broken_at: int | None

    @property
    def intact(self) -> bool:
        return self.broken_at is None


async def verify_chain(session: AsyncSession, chain_id: uuid.UUID) -> ChainCheck:
    """Recomputes every link of a chain, in order, and compares the end with its head."""
    head = await session.get(AuditChainHead, chain_id, populate_existing=True)
    columns = [getattr(AuditEvent, name) for name in HASHED_FIELDS]
    statement = (
        select(*columns, AuditEvent.prev_hash, AuditEvent.hash)
        .where(AuditEvent.chain_id == chain_id)
        .order_by(AuditEvent.chain_seq)
        .execution_options(yield_per=_BATCH)
    )
    expected_seq, prev_hash = 1, GENESIS
    rows = await session.stream(statement)
    async for row in rows.mappings():
        intact = row["chain_seq"] == expected_seq and row["prev_hash"] == prev_hash
        if not intact or row["hash"] != link(prev_hash, row):
            await rows.close()
            return ChainCheck(chain_id, expected_seq - 1, expected_seq)
        expected_seq, prev_hash = expected_seq + 1, row["hash"]
    last_seq, last_hash = (head.last_seq, head.last_hash) if head else (0, GENESIS)
    if (last_seq, last_hash) != (expected_seq - 1, prev_hash):
        return ChainCheck(chain_id, expected_seq - 1, expected_seq)
    return ChainCheck(chain_id, expected_seq - 1, None)


async def chain_ids(session: AsyncSession) -> list[uuid.UUID]:
    statement = select(AuditChainHead.chain_id).order_by(AuditChainHead.chain_id)
    return list((await session.execute(statement)).scalars())
