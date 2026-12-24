"""Builds the read models of warehouses and bins, with a fixed number of queries for a page."""

import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import StorageLocation, Warehouse
from app.modules.inventory.schemas.warehouses import (
    StorageLocationRead,
    StorageLocationSummary,
    WarehouseRead,
    WarehouseSummary,
)
from app.modules.inventory.services.places import StockNames
from app.modules.organizations.interface import Branch, BranchSummary, RecordStatus, find_all


async def warehouse_reads(
    session: AsyncSession, organization_id: uuid.UUID, warehouses: Collection[Warehouse]
) -> list[WarehouseRead]:
    branch_ids = {each.branch_id for each in warehouses}
    branches = await find_all(session, organization_id, Branch, branch_ids)
    return [
        WarehouseRead(
            **WarehouseSummary.model_validate(each).model_dump(),
            branch=BranchSummary.model_validate(branches[each.branch_id]),
            address=each.address,
            status=RecordStatus(each.status),
            version=each.version,
            created_at=each.created_at,
            updated_at=each.updated_at,
        )
        for each in warehouses
    ]


async def location_reads(
    session: AsyncSession, organization_id: uuid.UUID, locations: Collection[StorageLocation]
) -> list[StorageLocationRead]:
    names = StockNames(session, organization_id)
    warehouses = await names.warehouses({each.warehouse_id for each in locations})
    return [
        StorageLocationRead(
            **StorageLocationSummary.model_validate(each).model_dump(),
            warehouse=warehouses[each.warehouse_id],
            status=RecordStatus(each.status),
            version=each.version,
            created_at=each.created_at,
            updated_at=each.updated_at,
        )
        for each in locations
    ]
