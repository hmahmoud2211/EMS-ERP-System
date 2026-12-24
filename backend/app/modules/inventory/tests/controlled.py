"""Stock that is reserved, counted, and waiting for somebody's approval, for the access matrix."""

import uuid
from dataclasses import dataclass
from decimal import Decimal
from unittest.mock import Mock

from app.modules.inventory.enums import AdjustmentReason
from app.modules.inventory.schemas.adjustments import (
    AdjustmentLine,
    NegativeStockExceptionCreate,
    StockAdjustmentCreate,
)
from app.modules.inventory.schemas.counts import InventoryCountCreate
from app.modules.inventory.schemas.reorder import ReorderRuleCreate
from app.modules.inventory.schemas.requests import ApproveRequest
from app.modules.inventory.schemas.reservations import StockReservationCreate
from app.modules.inventory.services.adjustments import AdjustmentService
from app.modules.inventory.services.counts import CountService
from app.modules.inventory.services.negative_stock import NegativeStockService
from app.modules.inventory.services.reorder import ReorderRules
from app.modules.inventory.services.reservations import ReservationService
from app.modules.inventory.tests.stocked import Moved, access
from app.modules.inventory.tests.support import Stockroom
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration

ONE = Decimal(1)


@dataclass(frozen=True)
class Controlled:
    reservation_id: uuid.UUID
    adjustment_id: uuid.UUID
    exception_id: uuid.UUID
    approved_exception_id: uuid.UUID
    count_id: uuid.UUID
    counted_bin_id: uuid.UUID
    rule_id: uuid.UUID


async def control_stock(stockroom: Stockroom, moved: Moved) -> Controlled:
    """Each asked for by one person. The second exception was approved by another."""
    session, organization_id = stockroom.session, stockroom.organization_id
    asker = access(organization_id, (await stockroom.person()).user_id)
    approver = access(organization_id, (await stockroom.person()).user_id)
    place = {"product_id": moved.product_id, "location_id": moved.bin_id, "quantity": ONE}
    reservation = await ReservationService(session, asker).create(
        StockReservationCreate.model_validate(place | {"note": "Synthetic"}),
        Mock(spec=ModuleRegistry),
        Configuration({}),
    )
    reservation_id = reservation.id
    line = AdjustmentLine.model_validate(place | {"quantity": -ONE})
    adjustment = await AdjustmentService(session, asker).create(
        StockAdjustmentCreate(
            warehouse_id=moved.warehouse_id, reason=AdjustmentReason.LOSS, lines=[line]
        )
    )
    adjustment_id = adjustment.id
    exceptions = []
    for bin_id in (moved.bin_id, moved.other_bin_id):
        body = place | {"location_id": bin_id, "reason": "Synthetic"}
        exception = await NegativeStockService(session, asker).create(
            NegativeStockExceptionCreate.model_validate(body)
        )
        exceptions.append(exception.id)
    await NegativeStockService(session, approver).approve(exceptions[1], ApproveRequest(version=1))
    counted_id = await stockroom.warehouse()
    counted_bin_id = await stockroom.location(counted_id)
    count = await CountService(session, asker).create(InventoryCountCreate(warehouse_id=counted_id))
    count_id = count.id
    rule = await ReorderRules(session, asker).create(
        ReorderRuleCreate(
            product_id=moved.product_id,
            warehouse_id=moved.warehouse_id,
            minimum_quantity=ONE,
            reorder_point=ONE,
        )
    )
    return Controlled(
        reservation_id,
        adjustment_id,
        exceptions[0],
        exceptions[1],
        count_id,
        counted_bin_id,
        rule.id,
    )
