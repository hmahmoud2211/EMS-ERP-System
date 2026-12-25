"""The synthetic stock (stock_data), moved through the module's rules by the synthetic warehouse
keeper. An adjustment waits for the warehouse manager, and the main store is being counted: it is of
the branch that both of them work in."""

import uuid
from decimal import Decimal
from functools import partial
from typing import Any, Final

from sqlalchemy import select

from app.cli.runtime import Operator
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.seeding import Seeding
from app.cli.seed.stock_data import (
    BINS,
    BRANCH_STORE,
    BROKEN,
    CAME_IN,
    COUNT,
    DAMAGED,
    KEPT,
    MAIN_STORE,
    OPENING,
    REORDERED,
    RESERVED,
    SITE_VISIT,
    TO_BRANCH,
    WAREHOUSES,
    WENT_OUT,
    WENT_TO_BRANCH,
    Stock,
)
from app.core.permissions import AccessContext
from app.modules.inventory import permissions
from app.modules.inventory.enums import AdjustmentReason
from app.modules.inventory.models import (
    InventoryCount,
    ReorderRule,
    StockAdjustment,
    StockOperation,
    StockReservation,
    StorageLocation,
    Warehouse,
)
from app.modules.inventory.schemas.adjustments import StockAdjustmentCreate
from app.modules.inventory.schemas.counts import InventoryCountCreate
from app.modules.inventory.schemas.operations import (
    StockIssueCreate,
    StockReceiptCreate,
    StockTransferCreate,
)
from app.modules.inventory.schemas.reorder import ReorderRuleCreate
from app.modules.inventory.schemas.reservations import StockReservationCreate
from app.modules.inventory.schemas.warehouses import StorageLocationCreate, WarehouseCreate
from app.modules.inventory.services.adjustments import AdjustmentService
from app.modules.inventory.services.counts import CountService
from app.modules.inventory.services.operations import StockOperations
from app.modules.inventory.services.reorder import ReorderRules
from app.modules.inventory.services.reservations import ReservationService
from app.modules.inventory.services.warehouses import StorageLocationService, WarehouseService
from app.shared.services.configuration import Configuration

KEEPER: Final = f"automation.lead@{EMAIL_DOMAIN}"


async def seed_stock(seeding: Seeding) -> None:
    keeper = Operator(seeding.ids[KEEPER]).access(
        seeding.organization_id, permissions.WAREHOUSES_MANAGE
    )
    await _warehouses(seeding, keeper)
    for note, create in (
        (OPENING, _receive),
        (SITE_VISIT, _issue),
        (TO_BRANCH, _transfer),
    ):
        make = partial(create, seeding, keeper)
        await seeding.ensure("stock operations", note, StockOperation, make, by="note")
    reserve = partial(_reserve, seeding, keeper)
    await seeding.ensure("reservations", KEPT, StockReservation, reserve, by="note")
    adjust = partial(_adjust, seeding, keeper)
    await seeding.ensure("stock adjustments", DAMAGED, StockAdjustment, adjust, by="note")
    body = InventoryCountCreate(warehouse_id=seeding.ids[MAIN_STORE], note=COUNT)
    count = partial(CountService(seeding.session, keeper).create, body)
    await seeding.ensure("inventory counts", COUNT, InventoryCount, count, by="note")
    await _reorder_points(seeding, keeper)


async def _reorder_points(seeding: Seeding, keeper: AccessContext) -> None:
    """A rule has no name of its own: the product and the warehouse tell whether it is there."""
    warehouse_id = seeding.ids[MAIN_STORE]
    statement = select(ReorderRule.product_id).where(ReorderRule.warehouse_id == warehouse_id)
    there = set((await seeding.session.execute(statement)).scalars())
    for product, minimum, point, quantity in REORDERED:
        if seeding.ids[product] in there:
            continue
        payload = ReorderRuleCreate(
            product_id=seeding.ids[product],
            warehouse_id=warehouse_id,
            minimum_quantity=Decimal(minimum),
            reorder_point=Decimal(point),
            reorder_quantity=Decimal(quantity),
        )
        await ReorderRules(seeding.session, keeper).create(payload)
        seeding.created["reorder points"] += 1


async def _warehouses(seeding: Seeding, keeper: AccessContext) -> None:
    warehouses = WarehouseService(seeding.session, keeper)
    for code, name_en, name_ar, branch in WAREHOUSES:
        payload = WarehouseCreate(
            code=code, name_en=name_en, name_ar=name_ar, branch_id=seeding.ids[branch]
        )
        create = partial(warehouses.create, payload)
        await seeding.ensure("warehouses", code, Warehouse, create)
    bins = StorageLocationService(seeding.session, keeper)
    for warehouse, code, name_en, name_ar, holds_damaged in BINS:
        location = StorageLocationCreate(
            warehouse_id=seeding.ids[warehouse],
            code=code,
            name_en=name_en,
            name_ar=name_ar,
            holds_damaged=holds_damaged,
        )
        await seeding.ensure(
            "storage locations", code, StorageLocation, partial(bins.create, location)
        )


async def _bin(seeding: Seeding, warehouse: str, code: str) -> uuid.UUID:
    statement = select(StorageLocation.id).where(
        StorageLocation.warehouse_id == seeding.ids[warehouse], StorageLocation.code == code
    )
    return (await seeding.session.execute(statement)).scalar_one()


async def _line(seeding: Seeding, stock: Stock, place: str = "location_id") -> dict[str, Any]:
    line = {
        "product_id": seeding.ids[stock.product],
        "quantity": Decimal(stock.quantity),
        place: await _bin(seeding, MAIN_STORE, stock.bin),
        "lot_number": stock.lot,
    }
    return line | ({"serial_numbers": list(stock.serials)} if stock.serials else {})


async def _receive(seeding: Seeding, keeper: AccessContext) -> StockOperation:
    lines = []
    for each in CAME_IN:
        came = {"unit_cost": Decimal(each.unit_cost or 0), "expires_on": each.expires_on}
        lines.append(await _line(seeding, each) | came)
    payload = StockReceiptCreate.model_validate(_whole(seeding, OPENING, lines))
    return await StockOperations(seeding.session, keeper).receive(payload)


async def _issue(seeding: Seeding, keeper: AccessContext) -> StockOperation:
    lines = [await _line(seeding, each) for each in WENT_OUT]
    payload = StockIssueCreate.model_validate(_whole(seeding, SITE_VISIT, lines))
    return await StockOperations(seeding.session, keeper).issue(payload)


async def _transfer(seeding: Seeding, keeper: AccessContext) -> StockOperation:
    to = {"to_location_id": await _bin(seeding, BRANCH_STORE, "MAIN")}
    lines = [await _line(seeding, each, "from_location_id") | to for each in WENT_TO_BRANCH]
    body = _whole(seeding, TO_BRANCH, lines) | {"to_warehouse_id": seeding.ids[BRANCH_STORE]}
    payload = StockTransferCreate.model_validate(body)
    return await StockOperations(seeding.session, keeper).transfer(payload)


async def _reserve(seeding: Seeding, keeper: AccessContext) -> StockReservation:
    body = await _line(seeding, RESERVED) | {"note": KEPT}
    payload = StockReservationCreate.model_validate(body)
    service = ReservationService(seeding.session, keeper)
    return await service.create(payload, seeding.runtime.registry, Configuration({}))


async def _adjust(seeding: Seeding, keeper: AccessContext) -> StockAdjustment:
    lines = [await _line(seeding, BROKEN)]
    body = _whole(seeding, DAMAGED, lines) | {"reason": AdjustmentReason.DAMAGE}
    payload = StockAdjustmentCreate.model_validate(body)
    return await AdjustmentService(seeding.session, keeper).create(payload)


def _whole(seeding: Seeding, note: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    return {"warehouse_id": seeding.ids[MAIN_STORE], "note": note, "lines": lines}
