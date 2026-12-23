"""Importing customers and their contacts from a file: `/api/v1/customer-imports` (Q-013, D-132)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.resources import Resources
from app.modules.crm.routers.common import CONFLICT_RESPONSES, TAGS, CreateDesk
from app.modules.crm.schemas.imports import (
    CustomerImportCheck,
    CustomerImportRead,
    CustomerImportRequest,
)
from app.modules.crm.services.imports.service import CustomerImportService

router = APIRouter(prefix="/customer-imports", tags=TAGS)


def _service(desk: CreateDesk, resources: Resources) -> CustomerImportService:
    return CustomerImportService(desk, resources.storage)


Service = Annotated[CustomerImportService, Depends(_service)]


@router.post("/actions/check", name="crm_check_import", responses=CONFLICT_RESPONSES)
async def check_import(payload: CustomerImportRequest, service: Service) -> CustomerImportCheck:
    """What is wrong with the file, row by row. Nothing is written."""
    return CustomerImportCheck.model_validate(await service.check(payload.file_id))


@router.post(
    "",
    name="crm_import_customers",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def import_customers(payload: CustomerImportRequest, service: Service) -> CustomerImportRead:
    """Adds every customer and contact in the file, or nothing: `409 crm.import_has_problems` when
    the check would find anything. The caller is their account manager. The file is deleted after
    it."""
    return CustomerImportRead.model_validate(await service.run(payload.file_id))
