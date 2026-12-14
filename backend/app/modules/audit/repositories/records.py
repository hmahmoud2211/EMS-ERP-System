"""Queries for the audit viewers. Read-only: nothing here writes (Rule §11).

Each viewer reads one table through a visibility condition that the service derives from the
caller's scope. None means the caller sees every row (`all`).
"""

import uuid
from typing import Any, Protocol

from sqlalchemy import ColumnElement, Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, defer

from app.shared.services.query import ListQuery, Page, paginate


class Viewed(Protocol):
    id: Any


class RecordRepository[ModelT: Viewed]:
    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
        visible: ColumnElement[bool] | None,
        *,
        list_deferred: tuple[InstrumentedAttribute[Any], ...] = (),
    ) -> None:
        self.session = session
        self.model = model
        self.visible = visible
        self.list_deferred = list_deferred

    def scoped(self) -> Select[ModelT]:
        statement = select(self.model)
        return statement if self.visible is None else statement.where(self.visible)

    async def get(self, record_id: uuid.UUID) -> ModelT | None:
        statement = self.scoped().where(self.model.id == record_id)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(self, query: ListQuery) -> Page[ModelT]:
        """A page of rows, without the columns that only the detail shows."""
        options = [defer(column, raiseload=True) for column in self.list_deferred]
        return await paginate(self.session, self.scoped().options(*options), query)
