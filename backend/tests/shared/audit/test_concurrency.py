"""Concurrent commits extend a chain one after the other: it never forks (D-073).

This test commits for real, as the API does, to a chain of its own that no other test reads. The
test database is dropped at the end of the session.
"""

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.shared.services.audit.chain import verify_chain
from tests.shared.audit.conftest import new_item

WRITERS = 8


async def test_concurrent_commits_append_in_turn(db_engine: AsyncEngine) -> None:
    organization_id = uuid.uuid7()
    sessions = async_sessionmaker(db_engine, expire_on_commit=False)

    async def write(number: int) -> None:
        async with sessions() as session:
            session.add(new_item(organization_id, name=f"Concurrent {number}"))
            await session.commit()

    await asyncio.gather(*(write(number) for number in range(WRITERS)))

    async with sessions() as session:
        check = await verify_chain(session, organization_id)
    assert (check.intact, check.events) == (True, WRITERS)
