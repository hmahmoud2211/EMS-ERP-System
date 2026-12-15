"""Checking sign-in passwords: backoff, temporary lock, suspension, and rehashing (SECURITY §3.9).

The service is called directly, so time can be moved by editing the account's timestamps.
"""

import uuid
from datetime import UTC, datetime, timedelta
from functools import partial

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from app.modules.users.services.credentials import (
    FailureReason,
    SignInOutcome,
    backoff,
    check_password,
)
from app.modules.users.services.passwords import Passwords
from app.modules.users.tests.factories import PASSWORD, Account, UserFactory
from app.shared.services.account_policy import DEFAULT_POLICY

LOCK_AFTER = DEFAULT_POLICY.lockout_threshold
LOCK_DURATION = DEFAULT_POLICY.lockout_duration
_check = partial(check_password, policy=DEFAULT_POLICY)

WRONG = "wrong-pass-phrase"


async def _user(session: AsyncSession, user_id: uuid.UUID) -> User:
    user = await session.get(User, user_id, populate_existing=True)
    assert user is not None
    return user


async def _rewind(session: AsyncSession, user_id: uuid.UUID, by: timedelta) -> None:
    """Moves the last failure and any lock into the past, as if `by` had passed."""
    user = await _user(session, user_id)
    values: dict[str, datetime | None] = {}
    if user.last_failed_login_at is not None:
        values["last_failed_login_at"] = user.last_failed_login_at - by
    if user.locked_until is not None:
        values["locked_until"] = user.locked_until - by
    await session.execute(update(User).where(User.id == user_id).values(**values))


@pytest.mark.parametrize(
    ("failures", "wait"), [(0, 0), (4, 0), (5, 1), (6, 2), (9, 16), (11, 60), (30, 60)]
)
def test_backoff_doubles_from_the_fifth_failure_up_to_a_minute(failures: int, wait: int) -> None:
    assert backoff(failures) == timedelta(seconds=wait)


async def test_the_right_password_signs_in_and_clears_failures(
    db_session: AsyncSession, passwords: Passwords, member: Account
) -> None:
    await _check(db_session, passwords, member.id, WRONG)
    result = await _check(db_session, passwords, member.id, PASSWORD)
    assert (result.outcome, result.user_id) == (SignInOutcome.OK, member.id)
    user = await _user(db_session, member.id)
    assert (user.failed_login_count, user.last_failed_login_at) == (0, None)
    assert user.last_login_at is not None
    assert user.version == 1  # Bookkeeping is not an edit.


async def test_unknown_accounts_fail_like_wrong_passwords(
    db_session: AsyncSession, passwords: Passwords
) -> None:
    result = await _check(db_session, passwords, None, PASSWORD)
    assert (result.outcome, result.user_id) == (SignInOutcome.INVALID, None)
    assert result.failure_reason is FailureReason.UNKNOWN_ACCOUNT


async def test_a_wrong_password_is_counted(
    db_session: AsyncSession, passwords: Passwords, member: Account
) -> None:
    result = await _check(db_session, passwords, member.id, WRONG)
    assert (result.outcome, result.failure_reason) == (
        SignInOutcome.INVALID,
        FailureReason.WRONG_PASSWORD,
    )
    assert (await _user(db_session, member.id)).failed_login_count == 1


async def test_backoff_refuses_even_the_right_password_without_counting(
    db_session: AsyncSession, passwords: Passwords, member: Account
) -> None:
    for _ in range(5):
        await _check(db_session, passwords, member.id, WRONG)
    waiting = await _check(db_session, passwords, member.id, PASSWORD, policy=DEFAULT_POLICY)
    assert (waiting.outcome, waiting.failure_reason) == (
        SignInOutcome.INVALID,
        FailureReason.BACKOFF,
    )
    assert (await _user(db_session, member.id)).failed_login_count == 5

    await _rewind(db_session, member.id, timedelta(seconds=2))
    assert (await _check(db_session, passwords, member.id, PASSWORD)).outcome is (SignInOutcome.OK)


async def test_the_tenth_failure_locks_for_fifteen_minutes(
    db_session: AsyncSession, passwords: Passwords, member: Account
) -> None:
    for attempt in range(1, LOCK_AFTER + 1):
        result = await _check(db_session, passwords, member.id, WRONG, policy=DEFAULT_POLICY)
        assert result.failure_reason is FailureReason.WRONG_PASSWORD
        assert result.locked_now is (attempt == LOCK_AFTER)
        await _rewind(db_session, member.id, timedelta(minutes=2))
    user = await _user(db_session, member.id)
    assert user.failed_login_count == 0
    assert user.locked_until is not None
    remaining = user.locked_until - datetime.now(UTC)
    assert LOCK_DURATION - timedelta(minutes=3) < remaining <= LOCK_DURATION

    locked = await _check(db_session, passwords, member.id, PASSWORD)
    assert (locked.outcome, locked.failure_reason) == (SignInOutcome.INVALID, FailureReason.LOCKED)

    await _rewind(db_session, member.id, LOCK_DURATION)
    assert (await _check(db_session, passwords, member.id, PASSWORD)).outcome is (SignInOutcome.OK)


async def test_a_suspended_account_is_reported_only_with_the_right_password(
    db_session: AsyncSession, passwords: Passwords, member: Account
) -> None:
    await db_session.execute(update(User).where(User.id == member.id).values(status="suspended"))
    wrong = await _check(db_session, passwords, member.id, WRONG)
    assert (wrong.outcome, wrong.failure_reason) == (
        SignInOutcome.INVALID,
        FailureReason.WRONG_PASSWORD,
    )
    right = await _check(db_session, passwords, member.id, PASSWORD)
    assert (right.outcome, right.failure_reason) == (
        SignInOutcome.SUSPENDED,
        FailureReason.SUSPENDED,
    )


async def test_an_account_without_a_password_never_signs_in(
    db_session: AsyncSession, passwords: Passwords, users: UserFactory
) -> None:
    user = await users.create(db_session)
    result = await _check(db_session, passwords, user.id, "")
    assert (result.outcome, result.failure_reason) == (
        SignInOutcome.INVALID,
        FailureReason.NO_PASSWORD,
    )


async def test_reports_a_forced_password_change(
    db_session: AsyncSession, passwords: Passwords, users: UserFactory
) -> None:
    user = await users.with_password(db_session, passwords, must_change_password=True)
    result = await _check(db_session, passwords, user.id, PASSWORD)
    assert (result.outcome, result.password_change_required) == (SignInOutcome.OK, True)


async def test_rehashes_a_password_made_with_other_parameters(
    db_session: AsyncSession, passwords: Passwords, users: UserFactory
) -> None:
    stronger = Passwords(time_cost=3, memory_kib=19456, parallelism=1)
    user = await users.with_password(db_session, stronger)
    old_hash = user.password_hash
    assert old_hash is not None
    assert passwords.needs_rehash(old_hash)

    assert (await _check(db_session, passwords, user.id, PASSWORD)).outcome is (SignInOutcome.OK)
    new_hash = (await _user(db_session, user.id)).password_hash
    assert new_hash is not None
    assert new_hash != old_hash
    assert not passwords.needs_rehash(new_hash)
    assert await passwords.verify(new_hash, PASSWORD)
