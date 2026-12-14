"""The password policy (SECURITY §3.1): length, not guessable, and none of the last five.

Length is checked by the `NewPassword` request field. Per-organization policies come with module
settings (P1-14).
"""

import uuid
from datetime import datetime
from typing import Final

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.users.models import PasswordHistory
from app.modules.users.services.passwords import Passwords
from app.modules.users.services.strength import is_guessable

# The current password counts as one of them.
REMEMBERED_PASSWORDS: Final = 5


def ensure_not_guessable(password: str, field: str, *context: str) -> None:
    """`too_common` for a common password, a simple pattern, or the account's own details."""
    if is_guessable(password, context):
        detail = field_detail(field, FieldErrorCode.TOO_COMMON)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


async def ensure_not_reused(
    session: AsyncSession, passwords: Passwords, user_id: uuid.UUID, password: str, field: str
) -> None:
    """`password_reused` if the password matches one of the last five."""
    statement = (
        select(PasswordHistory.password_hash)
        .where(PasswordHistory.user_id == user_id)
        .order_by(PasswordHistory.created_at.desc(), PasswordHistory.id.desc())
        .limit(REMEMBERED_PASSWORDS)
    )
    recent = list((await session.execute(statement)).scalars())
    if await passwords.matches_any(recent, password):
        detail = field_detail(field, FieldErrorCode.PASSWORD_REUSED)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


async def remember_password(
    session: AsyncSession, user_id: uuid.UUID, password_hash: str, at: datetime
) -> None:
    """Adds the new hash to the history and forgets those older than the last five."""
    session.add(PasswordHistory(user_id=user_id, password_hash=password_hash, created_at=at))
    await session.flush()
    kept = (
        select(PasswordHistory.id)
        .where(PasswordHistory.user_id == user_id)
        .order_by(PasswordHistory.created_at.desc(), PasswordHistory.id.desc())
        .limit(REMEMBERED_PASSWORDS)
    )
    forgotten = delete(PasswordHistory).where(
        PasswordHistory.user_id == user_id, PasswordHistory.id.not_in(kept)
    )
    await session.execute(forgotten)
