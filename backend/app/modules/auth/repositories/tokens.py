"""One-time tokens: password reset, email verification (SECURITY §3.6), and MFA challenges."""

import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import EmailVerificationToken, MfaChallenge, PasswordResetToken

type OneTimeToken = PasswordResetToken | EmailVerificationToken | MfaChallenge


class OneTimeTokenRepository[T: OneTimeToken]:
    def __init__(self, session: AsyncSession, model: type[T]) -> None:
        self.session = session
        self.model = model

    async def replace(self, token: T) -> None:
        """Adds `token` in place of the user's earlier ones of the kind: only the newest works."""
        model = self.model
        await self.session.execute(delete(model).where(model.user_id == token.user_id))
        self.session.add(token)
        await self.session.flush()

    async def usable(self, token_hash: bytes, now: datetime) -> T | None:
        """The unused, unexpired token with this hash, locked so it can be used only once."""
        model = self.model
        statement = (
            select(model)
            .where(model.token_hash == token_hash, model.used_at.is_(None), model.expires_at > now)
            .with_for_update()
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def discard(self, user_id: uuid.UUID) -> None:
        model = self.model
        await self.session.execute(delete(model).where(model.user_id == user_id))
