"""Queries for one kind of record an organization keeps. Repositories never commit (Rule §11).

Every query starts from `scoped()`, which applies the organization filter, so a record of another
organization is never found.
"""

import uuid
from collections.abc import Collection, Sequence
from typing import Any

from sqlalchemy import Select, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.query import ListQuery, Page, paginate


class RecordRepository[ModelT]:
    def __init__(
        self, session: AsyncSession, model: type[ModelT], organization_id: uuid.UUID, *options: Any
    ) -> None:
        self.session = session
        self.model: Any = model
        self.organization_id = organization_id
        # What to load with each record, such as its parent's summary.
        self.options = options

    def scoped(self, *conditions: Any) -> Select[ModelT]:
        statement: Select[ModelT] = select(self.model)
        return statement.where(
            self.model.organization_id == self.organization_id, *conditions
        ).options(*self.options)

    async def page(self, query: ListQuery) -> Page[ModelT]:
        return await paginate(self.session, self.scoped(), query)

    async def get(self, record_id: uuid.UUID, *, lock: bool = False) -> ModelT | None:
        """With fresh values. `lock` keeps it as it is until the transaction ends."""
        return await self.one(self.model.id == record_id, lock=lock)

    async def one(self, *conditions: Any, lock: bool = False) -> ModelT | None:
        statement = self.scoped(*conditions).execution_options(populate_existing=True)
        if lock:
            statement = statement.with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def all(self, *conditions: Any, order_by: Sequence[Any] = ()) -> Sequence[ModelT]:
        """Every one that matches, with fresh values: for a record's own few, never for a list."""
        statement = self.scoped(*conditions).order_by(*order_by)
        statement = statement.execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalars().all()

    async def among(
        self, ids: Collection[uuid.UUID], *, share: bool = False
    ) -> dict[uuid.UUID, ModelT]:
        """Those with these ids, by id. `share` keeps anyone else from changing them until the
        transaction ends; locked in one order, two postings can't wait for each other."""
        if not ids:
            return {}
        statement = self.scoped(self.model.id.in_(ids)).order_by(self.model.id)
        if share:
            statement = statement.with_for_update(read=True).execution_options(
                populate_existing=True
            )
        rows: Any = (await self.session.execute(statement)).scalars()
        return {row.id: row for row in rows}

    async def any(self, *conditions: Any) -> bool:
        statement = exists().where(self.model.organization_id == self.organization_id, *conditions)
        return bool(await self.session.scalar(select(statement)))
