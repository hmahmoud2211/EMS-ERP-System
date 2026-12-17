"""Public interface of `users`, the only part other modules may import (ARCHITECTURE §6.2).

- `User`, `UserStatus`, and `UserSummary`: for joins and read-only summaries, such as the
  per-request session check in `auth`.
- `find_user_id_by_email` and `check_password`: sign-in, with the lockout rules of SECURITY §3.9.
  `auth` owns the session that a successful check opens.
- `get_user_summary` and `get_user_type`: for responses, and for `employees` to check that the
  account it links to an employee is an internal one.
- `get_profile`: the signed-in user's own account, as `GET /me` shows it, for the bootstrap.
- `verify_second_factor`: a TOTP or recovery code, for MFA at sign-in and for step-up (§3.7).
- `get_recovery_account`, `reset_password`, and `mark_email_verified`: for the password-reset and
  email-verification flows of `auth` (SECURITY §3.6). `NewPassword` is the field for a new one.
- `active_internal_user_ids`: which accounts can act as staff, for approval routing (D-089).
- `may_take`: whether somebody can be put in charge of a record, such as a document or a customer,
  by a caller whose grant has to cover them.
- `user_summaries`: several accounts' summaries at once, for lists that name people.
- `contacts`: the active accounts among some, with the address and language to write to them in,
  for `notifications` (D-091).
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.i18n import DEFAULT_LOCALE
from app.modules.users.enums import UserStatus, UserType
from app.modules.users.models import User
from app.modules.users.repositories.users import UserRepository
from app.modules.users.schemas.fields import NewPassword
from app.modules.users.schemas.me import MeRead
from app.modules.users.schemas.users import UserSummary
from app.modules.users.services.assignment import may_take
from app.modules.users.services.credentials import (
    FailureReason,
    SignInOutcome,
    SignInResult,
)
from app.modules.users.services.credentials import check_password as _check_password
from app.modules.users.services.passwords import passwords_for
from app.modules.users.services.recovery import (
    RecoveryAccount,
    get_recovery_account,
    mark_email_verified,
)
from app.modules.users.services.recovery import reset_password as _reset_password
from app.modules.users.services.second_factor import SecondFactorCheck
from app.modules.users.services.second_factor import (
    verify_second_factor as _verify_second_factor,
)
from app.shared.services.account_policy import AccountPolicy
from app.shared.services.email import EmailQueue
from app.shared.services.encryption import secret_box_for

__all__ = [
    "Contact",
    "FailureReason",
    "MeRead",
    "NewPassword",
    "RecoveryAccount",
    "SecondFactorCheck",
    "SignInOutcome",
    "SignInResult",
    "User",
    "UserStatus",
    "UserSummary",
    "UserType",
    "active_internal_user_ids",
    "check_password",
    "contacts",
    "find_user_id_by_email",
    "get_profile",
    "get_recovery_account",
    "get_user_summary",
    "get_user_type",
    "mark_email_verified",
    "may_take",
    "reset_password",
    "user_summaries",
    "verify_second_factor",
]


async def active_internal_user_ids(
    session: AsyncSession, user_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """The active internal accounts among `user_ids`."""
    if not user_ids:
        return set()
    statement = select(User.id).where(
        User.id.in_(user_ids),
        User.status == UserStatus.ACTIVE,
        User.user_type == UserType.INTERNAL,
    )
    return set((await session.execute(statement)).scalars())


@dataclass(frozen=True, slots=True)
class Contact:
    user_id: uuid.UUID
    email: str
    # The account's language, else the default one.
    locale: str


async def contacts(
    session: AsyncSession, user_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Contact]:
    """The active accounts among `user_ids`, of any type."""
    if not user_ids:
        return {}
    statement = select(User.id, User.email, User.preferred_locale).where(
        User.id.in_(user_ids), User.status == UserStatus.ACTIVE
    )
    rows = (await session.execute(statement)).all()
    return {
        row.id: Contact(row.id, row.email, row.preferred_locale or DEFAULT_LOCALE) for row in rows
    }


async def user_summaries(
    session: AsyncSession, user_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, UserSummary]:
    if not user_ids:
        return {}
    rows = await session.execute(select(User).where(User.id.in_(user_ids)))
    return {user.id: UserSummary.model_validate(user) for user in rows.scalars()}


async def find_user_id_by_email(session: AsyncSession, email: str) -> uuid.UUID | None:
    return await UserRepository(session).id_by_email(email)


async def check_password(
    session: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID | None,
    password: str,
    *,
    policy: AccountPolicy,
) -> SignInResult:
    """Checks a sign-in password and keeps the failure count, under the account's policy (its
    lockout and maximum age). The caller commits.

    Pass `user_id=None` for an unknown identifier: a dummy hash is still verified, so the answer
    takes as long as for a real account.
    """
    passwords = passwords_for(settings)
    return await _check_password(session, passwords, user_id, password, policy=policy)


async def get_user_summary(session: AsyncSession, user_id: uuid.UUID) -> UserSummary | None:
    user = await UserRepository(session).get(user_id)
    return UserSummary.model_validate(user) if user is not None else None


async def get_profile(session: AsyncSession, user_id: uuid.UUID) -> MeRead | None:
    user = await UserRepository(session).get(user_id)
    return MeRead.model_validate(user) if user is not None else None


async def get_user_type(session: AsyncSession, user_id: uuid.UUID) -> UserType | None:
    """The account's type, or None when there is no such account."""
    user = await UserRepository(session).get(user_id)
    return UserType(user.user_type) if user is not None else None


async def reset_password(
    session: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID,
    password: str,
    emails: EmailQueue,
    *,
    policy: AccountPolicy,
) -> None:
    """Applies the account's password policy and sets the password; the caller commits and ends
    sessions."""
    passwords = passwords_for(settings)
    await _reset_password(session, passwords, user_id, password, emails, policy=policy)


async def verify_second_factor(
    session: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID,
    code: str,
    *,
    allow_recovery_code: bool,
    emails: EmailQueue | None = None,
) -> SecondFactorCheck:
    """Checks a TOTP code (never twice) or, if allowed, uses up a recovery code. Caller commits.

    `emails` receives the notice that a recovery code was used.
    """
    box = secret_box_for(settings)
    return await _verify_second_factor(
        session, box, user_id, code, allow_recovery_code=allow_recovery_code, emails=emails
    )
