"""Which advisory locks the test's connection holds, to check that a rule takes its lock."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# A bigint key is split across classid (high 32 bits) and objid (low 32 bits), with objsubid 1.
_HELD = text(
    "SELECT (classid::bigint << 32) | objid::bigint FROM pg_locks "
    "WHERE locktype = 'advisory' AND objsubid = 1 AND pid = pg_backend_pid()"
)


async def held_advisory_locks(session: AsyncSession) -> set[int]:
    return set((await session.execute(_HELD)).scalars())
