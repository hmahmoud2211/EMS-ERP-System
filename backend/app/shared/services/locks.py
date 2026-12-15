"""Transaction-scoped advisory locks, for rules that span rows no single row lock covers.

For example, "no loop in the reporting line" depends on many employee rows at once. Every
transaction that could break the rule takes the same lock first, so they run one at a time and each
sees what the previous one committed. PostgreSQL releases the lock when the transaction ends, so it
can't leak; rolling back to a savepoint taken before the lock releases it too.
"""

import hashlib
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


def lock_key(name: str, scope_id: uuid.UUID) -> int:
    """A stable signed 64-bit key for the lock `name` on one id, such as an organization's."""
    digest = hashlib.blake2b(f"{name}:{scope_id}".encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=True)


async def lock_for_transaction(
    session: AsyncSession, name: str, organization_id: uuid.UUID
) -> None:
    """Waits for the lock `name` in the organization, then holds it until the transaction ends."""
    key = lock_key(name, organization_id)
    await session.execute(select(func.pg_advisory_xact_lock(key)))
