"""The usage-check registry: how a lower module asks whether higher modules use a record."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.registries import ModuleRegistry, RegistryError
from app.shared.services.locks import lock_key
from app.shared.services.usage import USAGE_LOCK, UsageCheck, UsageChecks
from tests.support.locks import held_advisory_locks


def _answers(result: bool, calls: list[str], name: str) -> UsageCheck:
    async def check(_: AsyncSession, __: uuid.UUID, ___: uuid.UUID) -> bool:
        calls.append(name)
        return result

    return check


async def test_a_record_is_in_use_when_any_check_finds_a_user(db_session: AsyncSession) -> None:
    calls: list[str] = []
    checks = UsageChecks(
        {
            "module.thing": [_answers(False, calls, "first"), _answers(True, calls, "second")],
            "module.other": [_answers(False, calls, "other")],
        }
    )
    record = (uuid.uuid7(), uuid.uuid7())
    assert await checks.in_use(db_session, "module.thing", *record)
    assert not await checks.in_use(db_session, "module.other", *record)
    assert not await checks.in_use(db_session, "module.unchecked", *record)
    assert calls == ["first", "second", "other"]


async def test_the_checks_stop_at_the_first_user(db_session: AsyncSession) -> None:
    calls: list[str] = []
    checks = UsageChecks({"module.thing": [_answers(True, calls, "a"), _answers(True, calls, "b")]})
    assert await checks.in_use(db_session, "module.thing", uuid.uuid7(), uuid.uuid7())
    assert calls == ["a"]


async def test_asking_holds_the_organizations_usage_lock(db_session: AsyncSession) -> None:
    """A new use of the record waits for this transaction, so the answer holds until it ends."""
    organization_id = uuid.uuid7()
    await UsageChecks({}).in_use(db_session, "module.thing", organization_id, uuid.uuid7())
    assert lock_key(USAGE_LOCK, organization_id) in await held_advisory_locks(db_session)


def test_a_check_is_registered_once_per_target() -> None:
    registry = ModuleRegistry()
    check = _answers(False, [], "check")
    registry.add_usage_check("module.thing", check)
    registry.add_usage_check("module.other", check)
    with pytest.raises(RegistryError, match="already registered"):
        registry.add_usage_check("module.thing", check)
    assert registry.usage_checks == {"module.thing": [check], "module.other": [check]}
