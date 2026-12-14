"""Queries for the permission catalogue. Repositories never commit (Rule §11)."""

from collections.abc import Iterable

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.models import Permission
from app.shared.services.query import ListQuery, Page, paginate


class PermissionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def current(self) -> Select[Permission]:
        """Permissions still in the code registry; deprecated ones grant nothing."""
        return select(Permission).where(Permission.deprecated_at.is_(None))

    async def page(self, query: ListQuery) -> Page[Permission]:
        return await paginate(self.session, self.current(), query)

    async def by_codes(self, codes: Iterable[str]) -> dict[str, Permission]:
        statement = self.current().where(Permission.code.in_(sorted(set(codes))))
        return {row.code: row for row in (await self.session.execute(statement)).scalars()}

    async def everything(self) -> list[Permission]:
        """Every row, deprecated ones included, for the sync."""
        return list((await self.session.execute(select(Permission))).scalars())
