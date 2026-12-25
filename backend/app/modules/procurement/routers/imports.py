"""Importing suppliers and their contacts from a file: `/supplier-imports` (Q-013, D-174)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.resources import Resources
from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, ManageDesk
from app.modules.procurement.schemas.imports import (
    SupplierImportCheck,
    SupplierImportRead,
    SupplierImportRequest,
)
from app.modules.procurement.services.imports.service import SupplierImportService

router = APIRouter(prefix="/supplier-imports", tags=TAGS)


def _service(desk: ManageDesk, resources: Resources) -> SupplierImportService:
    return SupplierImportService(desk, resources.storage)


Service = Annotated[SupplierImportService, Depends(_service)]


@router.post("/actions/check", name="procurement_check_import", responses=CONFLICT_RESPONSES)
async def check_import(payload: SupplierImportRequest, service: Service) -> SupplierImportCheck:
    """What is wrong with the file, row by row. Nothing is written."""
    return SupplierImportCheck.model_validate(await service.check(payload.file_id))


@router.post(
    "",
    name="procurement_import_suppliers",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def import_suppliers(payload: SupplierImportRequest, service: Service) -> SupplierImportRead:
    """Adds every supplier and contact in the file, or nothing: `409
    procurement.import_has_problems` when the check would find anything. They aren't on the
    approved list yet. The file is deleted after it."""
    return SupplierImportRead.model_validate(await service.run(payload.file_id))
