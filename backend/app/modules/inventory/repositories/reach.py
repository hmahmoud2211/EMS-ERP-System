"""Which warehouses a grant reaches, and so which stock (PERMISSIONS §3, D-162).

A warehouse belongs to a branch. A branch's grant reaches the branch's own, an organization-wide
one reaches all of them, and any other none. A transfer is seen from both of its ends.
"""

from typing import Any

from sqlalchemy import ColumnElement, Select, exists, or_, select, true

from app.modules.inventory.models import StockMove, StockOperation, StorageLocation, Warehouse
from app.shared.services.scope import OrgScope


class StockReach:
    def __init__(self, scope: OrgScope) -> None:
        self.organization_id = scope.organization_id
        self.reach = scope.narrow_reach

    def warehouses(self) -> ColumnElement[bool]:
        return true() if self.reach is None else self.reach.in_branches(Warehouse.branch_id)

    def in_warehouse(self, column: Any) -> ColumnElement[bool]:
        """Rows whose warehouse is reached."""
        if self.reach is None:
            return true()
        condition: ColumnElement[bool] = column.in_(self._warehouse_ids())
        return condition

    def in_location(self, column: Any) -> ColumnElement[bool]:
        """Rows whose bin is in a warehouse that is reached."""
        if self.reach is None:
            return true()
        bins = select(StorageLocation.id).where(
            StorageLocation.organization_id == self.organization_id,
            StorageLocation.warehouse_id.in_(self._warehouse_ids()),
        )
        condition: ColumnElement[bool] = column.in_(bins)
        return condition

    def operations(self) -> ColumnElement[bool]:
        if self.reach is None:
            return true()
        return or_(
            self.in_warehouse(StockOperation.warehouse_id),
            self.in_warehouse(StockOperation.to_warehouse_id),
        )

    def moves(self) -> ColumnElement[bool]:
        if self.reach is None:
            return true()
        reached = select(StockOperation.id).where(
            StockOperation.organization_id == self.organization_id, self.operations()
        )
        return StockMove.operation_id.in_(reached)

    def moved(self, move_column: Any, column: Any) -> ColumnElement[bool]:
        """Lots or serial numbers that were ever in a warehouse that is reached."""
        if self.reach is None:
            return true()
        return exists().where(
            StockMove.organization_id == self.organization_id, move_column == column, self.moves()
        )

    def _warehouse_ids(self) -> Select[Any]:
        return select(Warehouse.id).where(
            Warehouse.organization_id == self.organization_id, self.warehouses()
        )
