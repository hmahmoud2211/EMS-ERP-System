"""Importing products from a file: `/product-imports` (Q-013, D-174)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.resources import Resources
from app.modules.inventory.routers.common import CONFLICT_RESPONSES, TAGS, CanManageProducts
from app.modules.inventory.schemas.imports import (
    ProductImportCheck,
    ProductImportRead,
    ProductImportRequest,
)
from app.modules.inventory.services.imports.service import ProductImportService

router = APIRouter(prefix="/product-imports", tags=TAGS)


def _service(
    session: DbSession, access: CanManageProducts, resources: Resources
) -> ProductImportService:
    return ProductImportService(session, access, resources.storage)


Service = Annotated[ProductImportService, Depends(_service)]


@router.post("/actions/check", name="inventory_check_import", responses=CONFLICT_RESPONSES)
async def check_import(payload: ProductImportRequest, service: Service) -> ProductImportCheck:
    """What is wrong with the file, row by row. Nothing is written."""
    return ProductImportCheck.model_validate(await service.check(payload.file_id))


@router.post(
    "",
    name="inventory_import_products",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def import_products(payload: ProductImportRequest, service: Service) -> ProductImportRead:
    """Adds every product in the file, or nothing: `409 inventory.import_has_problems` when the
    check would find anything. The file is deleted after it."""
    return ProductImportRead.model_validate(await service.run(payload.file_id))
