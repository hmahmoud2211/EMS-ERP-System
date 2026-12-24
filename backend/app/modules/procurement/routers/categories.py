"""The categories of suppliers: `/supplier-categories` (D-166). Whoever sees suppliers
reads the list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.procurement.repositories.specs import CATEGORY_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageSuppliers,
    CanView,
)
from app.modules.procurement.schemas.categories import (
    SupplierCategoryCreate,
    SupplierCategoryRead,
    SupplierCategoryUpdate,
)
from app.modules.procurement.services.categories import SupplierCategoryService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/supplier-categories", tags=TAGS)
list_query = ListQueryDependency(CATEGORY_SPEC)
ITEM = "/{category_id}"


@router.get("", name="procurement_list_supplier_categories", openapi_extra=list_query.openapi_extra)
async def list_categories(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[SupplierCategoryRead]:
    page = await SupplierCategoryService(session, access).page(query)
    return ListResponse[SupplierCategoryRead].from_page(page, SupplierCategoryRead)


@router.post(
    "",
    name="procurement_create_supplier_category",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_category(
    payload: SupplierCategoryCreate,
    session: DbSession,
    access: CanManageSuppliers,
    request: Request,
    response: Response,
) -> SupplierCategoryRead:
    record = await SupplierCategoryService(session, access).create(payload)
    set_location(request, response, "procurement_get_supplier_category", category_id=record.id)
    return SupplierCategoryRead.model_validate(record)


@router.get(ITEM, name="procurement_get_supplier_category")
async def get_category(
    category_id: uuid.UUID, session: DbSession, access: CanView
) -> SupplierCategoryRead:
    return SupplierCategoryRead.model_validate(
        await SupplierCategoryService(session, access).get(category_id)
    )


@router.patch(ITEM, name="procurement_update_supplier_category", responses=CONFLICT_RESPONSES)
async def update_category(
    category_id: uuid.UUID,
    payload: SupplierCategoryUpdate,
    session: DbSession,
    access: CanManageSuppliers,
) -> SupplierCategoryRead:
    """A new name shows on every supplier that is in it."""
    record = await SupplierCategoryService(session, access).update(category_id, payload)
    return SupplierCategoryRead.model_validate(record)


@router.delete(
    ITEM,
    name="procurement_delete_supplier_category",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_category(
    category_id: uuid.UUID, session: DbSession, access: CanManageSuppliers
) -> None:
    """One that nothing refers to: `409 record_in_use` otherwise."""
    await SupplierCategoryService(session, access).delete(category_id)


@router.post(
    f"{ITEM}/actions/activate",
    name="procurement_activate_supplier_category",
    responses=CONFLICT_RESPONSES,
)
async def activate_category(
    category_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageSuppliers,
) -> SupplierCategoryRead:
    record = await SupplierCategoryService(session, access).activate(category_id, payload.version)
    return SupplierCategoryRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="procurement_deactivate_supplier_category",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_category(
    category_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageSuppliers,
) -> SupplierCategoryRead:
    """It can't be newly chosen, and stays on the suppliers that are in it."""
    record = await SupplierCategoryService(session, access).deactivate(category_id, payload.version)
    return SupplierCategoryRead.model_validate(record)
