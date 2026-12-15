"""The password policy (SECURITY §3.1): length, character kinds, not guessable, not reused.

The rules come from the account's policy (`AccountPolicy`, D-074): the strictest of its
organizations' policies, or SECURITY's defaults. The `NewPassword` request field only enforces the
absolute limits; the policy's own minimum is checked here.
"""

import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.users.models import PasswordHistory, User
from app.modules.users.services.passwords import Passwords
from app.modules.users.services.strength import is_guessable
from app.shared.services.account_policy import AccountPolicy


def _refuse(field: str, code: FieldErrorCode, params: dict[str, object] | None = None) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code, params)])


def _missing_kinds(password: str, policy: AccountPolicy) -> list[str]:
    kinds = (
        ("upper", policy.require_upper, any(c.isupper() for c in password)),
        ("lower", policy.require_lower, any(c.islower() for c in password)),
        ("digit", policy.require_digit, any(c.isdigit() for c in password)),
        ("symbol", policy.require_symbol, any(not c.isalnum() for c in password)),
    )
    return [name for name, required, present in kinds if required and not present]


def ensure_meets_policy(password: str, policy: AccountPolicy, field: str) -> None:
    """`too_short` below the policy's minimum, `missing_characters` without a required kind."""
    if len(password) < policy.min_length:
        raise _refuse(field, FieldErrorCode.TOO_SHORT, {"min_length": policy.min_length})
    missing = _missing_kinds(password, policy)
    if missing:
        raise _refuse(field, FieldErrorCode.MISSING_CHARACTERS, {"missing": missing})


def ensure_not_guessable(password: str, field: str, *context: str) -> None:
    """`too_common` for a common password, a simple pattern, or the account's own details."""
    if is_guessable(password, context):
        raise _refuse(field, FieldErrorCode.TOO_COMMON)


async def ensure_not_reused(
    session: AsyncSession,
    passwords: Passwords,
    user_id: uuid.UUID,
    password: str,
    field: str,
    *,
    policy: AccountPolicy,
) -> None:
    """`password_reused` if the password matches one of the policy's last passwords. The current
    one counts as one of them."""
    statement = (
        select(PasswordHistory.password_hash)
        .where(PasswordHistory.user_id == user_id)
        .order_by(PasswordHistory.created_at.desc(), PasswordHistory.id.desc())
        .limit(policy.history_count)
    )
    recent = list((await session.execute(statement)).scalars())
    if await passwords.matches_any(recent, password):
        raise _refuse(field, FieldErrorCode.PASSWORD_REUSED)


async def check_new_password(
    session: AsyncSession,
    passwords: Passwords,
    user: User,
    password: str,
    field: str,
    *,
    policy: AccountPolicy,
) -> None:
    """Every rule a password set by its own user must meet."""
    ensure_meets_policy(password, policy, field)
    ensure_not_guessable(password, field, user.email, user.display_name)
    await ensure_not_reused(session, passwords, user.id, password, field, policy=policy)


async def remember_password(
    session: AsyncSession,
    user_id: uuid.UUID,
    password_hash: str,
    at: datetime,
    *,
    policy: AccountPolicy,
) -> None:
    """Adds the new hash to the history and forgets those the policy no longer needs."""
    session.add(PasswordHistory(user_id=user_id, password_hash=password_hash, created_at=at))
    await session.flush()
    kept = (
        select(PasswordHistory.id)
        .where(PasswordHistory.user_id == user_id)
        .order_by(PasswordHistory.created_at.desc(), PasswordHistory.id.desc())
        .limit(policy.history_count)
    )
    forgotten = delete(PasswordHistory).where(
        PasswordHistory.user_id == user_id, PasswordHistory.id.not_in(kept)
    )
    await session.execute(forgotten)
