"""Transaction-scoped advisory locks (`app.shared.services.locks`)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.locks import lock_for_transaction, lock_key
from tests.support.locks import held_advisory_locks


def test_keys_are_stable_and_separate_names_and_organizations() -> None:
    first, second = uuid.uuid7(), uuid.uuid7()
    assert lock_key("module.rule", first) == lock_key("module.rule", first)
    keys = {lock_key(name, org) for name in ("a.rule", "b.rule") for org in (first, second)}
    assert len(keys) == 4
    assert all(-(2**63) <= key < 2**63 for key in keys)


async def test_a_lock_is_held_until_the_transaction_ends(db_session: AsyncSession) -> None:
    organization_id = uuid.uuid7()
    key = lock_key("module.rule", organization_id)
    async with db_session.begin_nested():
        await lock_for_transaction(db_session, "module.rule", organization_id)
    assert key in await held_advisory_locks(db_session)
    # Taking it again in the same transaction doesn't wait.
    await lock_for_transaction(db_session, "module.rule", organization_id)


async def test_rolling_back_to_an_earlier_savepoint_releases_it(db_session: AsyncSession) -> None:
    organization_id = uuid.uuid7()
    savepoint = await db_session.begin_nested()
    await lock_for_transaction(db_session, "module.rule", organization_id)
    await savepoint.rollback()
    assert lock_key("module.rule", organization_id) not in await held_advisory_locks(db_session)
