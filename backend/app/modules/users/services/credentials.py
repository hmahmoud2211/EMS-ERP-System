"""Checking a password at sign-in, with progressive backoff and a temporary lock (SECURITY §3.9).

- From the 5th consecutive failure, the account waits `2^(n-5)` seconds (at most 60) between
  attempts.
- The 10th consecutive failure locks it for 15 minutes and starts the count again.
- Attempts during a wait or a lock fail without being counted, and still verify a dummy hash, so
  their timing matches a real check. Locks are never permanent; `users.unlock` clears them early.

A suspended account is reported only when the password is right, so the response never tells an
attacker that an account exists.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.enums import UserStatus
from app.modules.users.models import User
from app.modules.users.repositories.users import UserRepository
from app.modules.users.services.passwords import Passwords

BACKOFF_AFTER: Final = 5
LOCK_AFTER: Final = 10
LOCK_DURATION: Final = timedelta(minutes=15)
MAX_BACKOFF: Final = timedelta(seconds=60)


class SignInOutcome(StrEnum):
    OK = "ok"
    INVALID = "invalid"
    SUSPENDED = "suspended"


class FailureReason(StrEnum):
    """Why a sign-in failed, for the login history only. The caller always sees one answer."""

    UNKNOWN_ACCOUNT = "unknown_account"
    WRONG_PASSWORD = "wrong_password"  # noqa: S105  # A reason code, not a credential.
    NO_PASSWORD = "no_password"  # noqa: S105
    LOCKED = "locked"
    BACKOFF = "backoff"
    SUSPENDED = "suspended"


@dataclass(frozen=True)
class SignInResult:
    outcome: SignInOutcome
    user_id: uuid.UUID | None = None
    failure_reason: FailureReason | None = None
    # This attempt was the one that locked the account.
    locked_now: bool = False
    password_change_required: bool = False
    # The password was right, and sign-in still needs a second-factor code (SECURITY §3.2).
    mfa_required: bool = False


def backoff(failures: int) -> timedelta:
    """The wait after `failures` consecutive failures."""
    if failures < BACKOFF_AFTER:
        return timedelta(0)
    return min(timedelta(seconds=2 ** (failures - BACKOFF_AFTER)), MAX_BACKOFF)


def _waiting_reason(user: User, now: datetime) -> FailureReason | None:
    if user.locked_until is not None and user.locked_until > now:
        return FailureReason.LOCKED
    last_failure = user.last_failed_login_at
    if last_failure is not None and last_failure + backoff(user.failed_login_count) > now:
        return FailureReason.BACKOFF
    return None


async def check_password(
    session: AsyncSession, passwords: Passwords, user_id: uuid.UUID | None, password: str
) -> SignInResult:
    """Checks the password and updates the account's failure count. The caller commits."""
    repository = UserRepository(session)
    user = await repository.get(user_id, for_update=True) if user_id is not None else None
    if user is None:
        await passwords.verify(None, password)
        return SignInResult(SignInOutcome.INVALID, failure_reason=FailureReason.UNKNOWN_ACCOUNT)
    now = datetime.now(UTC)
    waiting = _waiting_reason(user, now)
    if waiting is not None:
        await passwords.verify(None, password)
        return SignInResult(SignInOutcome.INVALID, user.id, waiting)
    if not await passwords.verify(user.password_hash, password):
        return await _failed(repository, user, now)
    if user.status == UserStatus.SUSPENDED:
        return SignInResult(SignInOutcome.SUSPENDED, user.id, FailureReason.SUSPENDED)
    rehash = {}
    if user.password_hash is not None and passwords.needs_rehash(user.password_hash):
        rehash["password_hash"] = await passwords.hash(password)
    await repository.record_sign_in(user.id, now, **rehash)
    return SignInResult(
        SignInOutcome.OK,
        user.id,
        password_change_required=user.must_change_password,
        mfa_required=user.mfa_enabled,
    )


async def _failed(repository: UserRepository, user: User, now: datetime) -> SignInResult:
    reason = FailureReason.WRONG_PASSWORD
    if user.password_hash is None:
        reason = FailureReason.NO_PASSWORD
    failures = user.failed_login_count + 1
    if failures >= LOCK_AFTER:
        await repository.record_failure(user.id, 0, now, locked_until=now + LOCK_DURATION)
        return SignInResult(SignInOutcome.INVALID, user.id, reason, locked_now=True)
    await repository.record_failure(user.id, failures, now, locked_until=None)
    return SignInResult(SignInOutcome.INVALID, user.id, reason)
