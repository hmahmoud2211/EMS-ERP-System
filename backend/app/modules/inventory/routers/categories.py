"""The tree of product categories: `/product-categories` (D-161). Whoever sees the catalogue
reads it."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.specs import CATEGORY_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageProducts,
    CanView,
)
from app.modules.inventory.schemas.catalogs import (
    ProductCategoryCreate,
    ProductCategoryRead,
    ProductCategoryUpdate,
)
from app.modules.inventory.services.catalogs import ProductCategoryService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/product-categories", tags=TAGS)
list_query = ListQueryDependency(CATEGORY_SPEC)
ITEM = "/{category_id}"


@router.get("", name="inventory_list_product_categories", openapi_extra=list_query.openapi_extra)
async def list_product_categories(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ProductCategoryRead]:
    page = await ProductCategoryService(session, access).page(query)
    return ListResponse[ProductCategoryRead].from_page(page, ProductCategoryRead)


@router.post(
    "",
    name="inventory_create_product_category",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_product_category(
    payload: ProductCategoryCreate,
    session: DbSession,
    access: CanManageProducts,
    request: Request,
    response: Response,
) -> ProductCategoryRead:
    record = await ProductCategoryService(session, access).create(payload)
    set_location(request, response, "inventory_get_product_category", category_id=record.id)
    return ProductCategoryRead.model_validate(record)


@router.get(ITEM, name="inventory_get_product_category")
async def get_product_category(
    category_id: uuid.UUID, session: DbSession, access: CanView
) -> ProductCategoryRead:
    return ProductCategoryRead.model_validate(
        await ProductCategoryService(session, access).get(category_id)
    )


@router.patch(ITEM, name="inventory_update_product_category", responses=CONFLICT_RESPONSES)
async def update_product_category(
    category_id: uuid.UUID,
    payload: ProductCategoryUpdate,
    session: DbSession,
    access: CanManageProducts,
) -> ProductCategoryRead:
    """Another `parent_id` moves it with everything under it."""
    record = await ProductCategoryService(session, access).update(category_id, payload)
    return ProductCategoryRead.model_validate(record)


@router.delete(
    ITEM,
    name="inventory_delete_product_category",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_product_category(
    category_id: uuid.UUID, session: DbSession, access: CanManageProducts
) -> None:
    """One that nothing refers to: `409 record_in_use` otherwise."""
    await ProductCategoryService(session, access).delete(category_id)


@router.post(
    f"{ITEM}/actions/activate",
    name="inventory_activate_product_category",
    responses=CONFLICT_RESPONSES,
)
async def activate_product_category(
    category_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageProducts
) -> ProductCategoryRead:
    record = await ProductCategoryService(session, access).activate(category_id, payload.version)
    return ProductCategoryRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="inventory_deactivate_product_category",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_product_category(
    category_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageProducts
) -> ProductCategoryRead:
    """`409 inventory.active_dependents` while categories under it are in use."""
    record = await ProductCategoryService(session, access).deactivate(category_id, payload.version)
    return ProductCategoryRead.model_validate(record)
