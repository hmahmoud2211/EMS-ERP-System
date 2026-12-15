"""What `auth` needs from accounts to reset a password or verify an email (SECURITY §3.6).

`auth` owns the tokens and the emails that carry them. Setting the password stays here, so the
policy applies to a reset exactly as to a change.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.enums import UserStatus
from app.modules.users.repositories.users import UserRepository
from app.modules.users.services.notices import password_changed_email, recipient_locale
from app.modules.users.services.passwords import Passwords
from app.modules.users.services.policy import (
    check_new_password,
    remember_password,
)
from app.shared.services.account_policy import AccountPolicy
from app.shared.services.email import EmailQueue
from app.shared.services.records import apply, found


@dataclass(frozen=True)
class RecoveryAccount:
    id: uuid.UUID
    email: str
    display_name: str
    locale: str
    is_active: bool
    email_verified: bool


async def get_recovery_account(session: AsyncSession, user_id: uuid.UUID) -> RecoveryAccount | None:
    user = await UserRepository(session).get(user_id)
    if user is None:
        return None
    return RecoveryAccount(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        locale=recipient_locale(user),
        is_active=user.status == UserStatus.ACTIVE,
        email_verified=user.email_verified_at is not None,
    )


async def reset_password(
    session: AsyncSession,
    passwords: Passwords,
    user_id: uuid.UUID,
    password: str,
    emails: EmailQueue,
    *,
    policy: AccountPolicy,
) -> None:
    """Sets a new password after a reset. The caller commits and ends the sessions.

    The reset link proved the user reads the account's email, so it also counts as verifying it
    and clears any sign-in lock or forced change.
    """
    user = found(await UserRepository(session).get(user_id, for_update=True))
    await check_new_password(session, passwords, user, password, "new_password", policy=policy)
    now = datetime.now(UTC)
    password_hash = await passwords.hash(password)
    apply(
        user,
        {
            "password_hash": password_hash,
            "password_changed_at": now,
            "must_change_password": False,
            "failed_login_count": 0,
            "last_failed_login_at": None,
            "locked_until": None,
            "email_verified_at": user.email_verified_at or now,
        },
    )
    await session.flush()
    await remember_password(session, user.id, password_hash, now, policy=policy)
    emails.queue(password_changed_email(user))


async def mark_email_verified(session: AsyncSession, user_id: uuid.UUID, email: str) -> bool:
    """Marks the address verified, if it is still the account's address."""
    user = await UserRepository(session).get(user_id, for_update=True)
    if user is None or user.email != email:
        return False
    if user.email_verified_at is None:
        user.email_verified_at = datetime.now(UTC)
        await session.flush()
    return True
