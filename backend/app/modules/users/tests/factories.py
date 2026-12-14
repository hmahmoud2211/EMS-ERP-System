"""Synthetic user accounts for tests (Rule §24: no real personal data)."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import PasswordHistory, User
from app.modules.users.services.passwords import Passwords, passwords_for
from tests.support.factories import Factory

# For other modules' tests, which reach `users` only through its interface and tests package.
__all__ = ["PASSWORD", "Account", "Passwords", "UserFactory", "UserRecords", "passwords_for"]

# A synthetic password that meets the policy. Never a real one.
PASSWORD: Final = "synthetic-pass-phrase-1"


class UserFactory(Factory[User]):
    model = User

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "id": uuid.uuid7(),
            # Unique per run: sign-in rate limits are counted per email in the shared Redis.
            "email": f"synthetic.user{sequence}.{uuid.uuid7().hex[-10:]}@example.test",
            "display_name": f"Synthetic User {sequence:03d}",
        }

    async def with_password(
        self,
        session: AsyncSession,
        passwords: Passwords,
        password: str = PASSWORD,
        **overrides: Any,
    ) -> User:
        """An account with a password, remembered in its history like one set through the API."""
        now = datetime.now(UTC)
        password_hash = await passwords.hash(password)
        user = await self.create(
            session, password_hash=password_hash, password_changed_at=now, **overrides
        )
        session.add(PasswordHistory(user_id=user.id, password_hash=password_hash, created_at=now))
        await session.flush()
        return user


@dataclass(frozen=True)
class Account:
    """An account's id and email. Tests keep these, not ORM objects, across requests."""

    id: uuid.UUID
    email: str


@dataclass(frozen=True)
class UserRecords:
    """The account the record endpoints act on."""

    user_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        assert resource == "user"
        return self.user_id
