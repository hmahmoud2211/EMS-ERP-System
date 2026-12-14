"""Queries for user accounts. Repositories never commit (Rule §11).

Sign-in bookkeeping (failure counters, locks, the last sign-in) is written with Core UPDATE
statements: it is not an edit of the account, so it neither bumps `version` nor changes the author.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from app.shared.services.query import ListQuery, Page, paginate


class UserRepository:
    """`visible` limits lookups and lists to the accounts an administrator's grant covers."""

    def __init__(self, session: AsyncSession, visible: ColumnElement[bool] | None = None) -> None:
        self.session = session
        self.visible = visible

    def all(self) -> Select[User]:
        statement = select(User)
        return statement if self.visible is None else statement.where(self.visible)

    async def get(self, user_id: uuid.UUID, *, for_update: bool = False) -> User | None:
        """The account with fresh column values, or None."""
        statement = self.all().where(User.id == user_id).execution_options(populate_existing=True)
        if for_update:
            statement = statement.with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(self, query: ListQuery) -> Page[User]:
        return await paginate(self.session, self.all(), query)

    async def id_by_email(self, email: str) -> uuid.UUID | None:
        statement = select(User.id).where(func.lower(User.email) == email.strip().lower())
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def record_sign_in(self, user_id: uuid.UUID, at: datetime, **changes: Any) -> None:
        await self._bookkeeping(
            user_id,
            failed_login_count=0,
            last_failed_login_at=None,
            locked_until=None,
            last_login_at=at,
            **changes,
        )

    async def record_failure(
        self, user_id: uuid.UUID, count: int, at: datetime, locked_until: datetime | None
    ) -> None:
        await self._bookkeeping(
            user_id, failed_login_count=count, last_failed_login_at=at, locked_until=locked_until
        )

    async def _bookkeeping(self, user_id: uuid.UUID, **values: Any) -> None:
        statement = (
            update(User)
            .where(User.id == user_id)
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        await self.session.execute(statement)
