"""Builds the read models of operations and their moves, with a fixed number of queries for a page
(D-162). Costs are left out, not sent as null, where the caller may not see them."""

import uuid
from collections.abc import Collection, Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.inventory.enums import MoveKind
from app.modules.inventory.models import StockMove, StockOperation
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.repositories.stock import StockRepository
from app.modules.inventory.schemas.moves import (
    MOVE_COST_FIELDS,
    StockMoveListItem,
    StockMoveRead,
)
from app.modules.inventory.schemas.operations import (
    StockOperationListItem,
    StockOperationRead,
)
from app.modules.inventory.services.access import costs_seen_in
from app.modules.inventory.services.places import StockNames
from app.modules.users.interface import user_summaries
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import Money
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.schemas.sources import SourceRead
from app.shared.services.masking import without
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found


async def move_items(names: StockNames, moves: Sequence[StockMove]) -> list[StockMoveListItem]:
    await names.load(moves)
    ends = {each.from_location_id for each in moves} | {each.to_location_id for each in moves}
    places = await names.places(ends)
    operations: RecordRepository[StockOperation] = RecordRepository(
        names.session, StockOperation, names.organization_id
    )
    known = await operations.among({each.operation_id for each in moves})
    return [
        StockMoveListItem(
            id=each.id,
            operation_id=each.operation_id,
            operation_number=known[each.operation_id].number,
            kind=MoveKind(each.kind),
            **names.of(each),
            quantity=each.quantity,
            from_location=places.get(each.from_location_id),
            to_location=places.get(each.to_location_id),
            returned_move_id=each.returned_move_id,
            reservation_id=each.reservation_id,
            created_at=each.created_at,
        )
        for each in moves
    ]


def _source(operation: StockOperation) -> SourceRead | None:
    if operation.source_type is None or operation.source_id is None:
        return None
    return SourceRead(type=operation.source_type, id=operation.source_id)


class OperationViews:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.names = StockNames(session, access.organization_id)
        self.operations = RecordRepository(session, StockOperation, access.organization_id)
        self.reached = StockReach(access.scope).operations()

    async def page(self, query: ListQuery) -> ListResponse[StockOperationListItem]:
        statement = self.operations.scoped(self.reached)
        page: Page[StockOperation] = await paginate(self.session, statement, query)
        rows = await self._rows(page.items)
        return listed(page, [StockOperationListItem(**row) for row in rows])

    async def get(self, operation_id: uuid.UUID) -> StockOperationRead:
        operation = await self.operations.one(StockOperation.id == operation_id, self.reached)
        return await self.read(found(operation))

    async def read(self, operation: StockOperation) -> StockOperationRead:
        moves = await RecordRepository(self.session, StockMove, self.organization_id).all(
            StockMove.operation_id == operation.id, order_by=(StockMove.position,)
        )
        stock = StockRepository(self.session, self.organization_id)
        returned = await stock.returned({move.id for move in moves})
        costs = await self._sees_costs(operation)
        reads = []
        for move, item in zip(moves, await move_items(self.names, moves), strict=True):
            read = StockMoveRead(
                **dict(item),
                returned_quantity=returned.get(move.id, Decimal(0)),
                unit_cost=Money(amount=move.unit_cost, currency=move.currency_code),
                value=Money(amount=move.value, currency=move.currency_code),
                cost_variance=Money(amount=move.cost_variance, currency=move.currency_code),
            )
            reads.append(read if costs else without(read, MOVE_COST_FIELDS))
        [row] = await self._rows([operation])
        return StockOperationRead(**row, moves=reads)

    async def _sees_costs(self, operation: StockOperation) -> bool:
        ends = operation.warehouse_id, operation.to_warehouse_id
        named = {each for each in ends if each is not None}
        return bool(await costs_seen_in(self.session, self.access, named))

    async def _rows(self, operations: Collection[StockOperation]) -> list[dict[str, Any]]:
        ends = {each.warehouse_id for each in operations}
        ends |= {each.to_warehouse_id for each in operations if each.to_warehouse_id}
        warehouses = await self.names.warehouses({*ends})
        authors = await user_summaries(
            self.session, {each.created_by_id for each in operations if each.created_by_id}
        )
        return [
            {
                "id": each.id,
                "number": each.number,
                "kind": MoveKind(each.kind),
                "warehouse": warehouses[each.warehouse_id],
                "to_warehouse": warehouses.get(each.to_warehouse_id),
                "note": each.note,
                "adjustment_id": each.adjustment_id,
                "source": _source(each),
                "created_by": authors.get(each.created_by_id) if each.created_by_id else None,
                "created_at": each.created_at,
            }
            for each in operations
        ]
