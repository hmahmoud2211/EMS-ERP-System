"""Queries for sessions and refresh tokens. Repositories never commit (Rule §11)."""

import uuid
from datetime import datetime

from sqlalchemy import Row, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import SessionEndReason
from app.modules.auth.models import AuthSession, RefreshToken
from app.modules.users.interface import User


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def token_for_update(self, token_hash: bytes) -> RefreshToken | None:
        """The token, locked until the transaction ends, so two refreshes can't both use it."""
        statement = (
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def session_id_of(self, token_hash: bytes) -> uuid.UUID | None:
        statement = select(RefreshToken.session_id).where(RefreshToken.token_hash == token_hash)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def get_session(
        self, session_id: uuid.UUID, *, for_update: bool = False
    ) -> AuthSession | None:
        statement = (
            select(AuthSession)
            .where(AuthSession.id == session_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def unused_successor(self, token_id: uuid.UUID) -> RefreshToken | None:
        """The live token that replaced `token_id`, if the client has not used it yet."""
        statement = (
            select(RefreshToken)
            .where(
                RefreshToken.rotated_from_id == token_id,
                RefreshToken.used_at.is_(None),
                RefreshToken.revoked_at.is_(None),
            )
            .order_by(RefreshToken.issued_at.desc())
            .limit(1)
            .with_for_update()
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def access_state(
        self, user_id: uuid.UUID, session_id: uuid.UUID
    ) -> Row[datetime | None, datetime, datetime, str, bool] | None:
        """What each request checks: the session's revocation and expiry, and the account."""
        statement = (
            select(
                AuthSession.revoked_at,
                AuthSession.expires_at,
                AuthSession.authenticated_at,
                User.status,
                User.must_change_password,
            )
            .join(User, User.id == AuthSession.user_id)
            .where(AuthSession.id == session_id, AuthSession.user_id == user_id)
        )
        return (await self.session.execute(statement)).one_or_none()

    async def active_sessions(self, user_id: uuid.UUID, now: datetime) -> list[AuthSession]:
        statement = (
            select(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > now,
            )
            .order_by(AuthSession.last_seen_at.desc(), AuthSession.id)
        )
        return list((await self.session.execute(statement)).scalars())

    async def revoke(
        self,
        reason: SessionEndReason,
        now: datetime,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None = None,
        keep: uuid.UUID | None = None,
    ) -> list[uuid.UUID]:
        """Revokes the user's live sessions (or one of them) and their tokens; returns their ids."""
        conditions = [AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None)]
        if session_id is not None:
            conditions.append(AuthSession.id == session_id)
        if keep is not None:
            conditions.append(AuthSession.id != keep)
        statement = (
            update(AuthSession)
            .where(*conditions)
            .values(revoked_at=now, revoked_reason=reason)
            .returning(AuthSession.id)
            .execution_options(synchronize_session=False)
        )
        revoked = list((await self.session.execute(statement)).scalars())
        if revoked:
            tokens = (
                update(RefreshToken)
                .where(RefreshToken.session_id.in_(revoked), RefreshToken.revoked_at.is_(None))
                .values(revoked_at=now)
                .execution_options(synchronize_session=False)
            )
            await self.session.execute(tokens)
        return revoked

    async def mark_authenticated(self, session_id: uuid.UUID, at: datetime) -> None:
        """Step-up: the user proved who they are again in this session."""
        await self.session.execute(
            update(AuthSession).where(AuthSession.id == session_id).values(authenticated_at=at)
        )
