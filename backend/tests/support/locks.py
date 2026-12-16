"""Which advisory locks the test's connection holds, to check that a rule takes its lock, and
whether another connection waits for one it holds."""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# A bigint key is split across classid (high 32 bits) and objid (low 32 bits), with objsubid 1.
_HELD = text(
    "SELECT (classid::bigint << 32) | objid::bigint FROM pg_locks "
    "WHERE locktype = 'advisory' AND objsubid = 1 AND pid = pg_backend_pid()"
)


async def held_advisory_locks(session: AsyncSession) -> set[int]:
    return set((await session.execute(_HELD)).scalars())


# Not `pg_stat_activity`: a transaction that has read it never sees a connection opened later.
_WAITING = text(
    "SELECT EXISTS (SELECT FROM pg_locks "
    "WHERE NOT granted AND pg_backend_pid() = ANY(pg_blocking_pids(pid)))"
)


async def until_someone_waits(session: AsyncSession) -> None:
    """Returns once another connection waits for a lock this session holds."""
    async with asyncio.timeout(10):
        # PostgreSQL has no event to wait for.
        while not (await session.execute(_WAITING)).scalar_one():  # noqa: ASYNC110
            await asyncio.sleep(0.01)
