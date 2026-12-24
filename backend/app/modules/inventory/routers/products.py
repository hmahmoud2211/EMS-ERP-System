"""Products: `/products` (D-161). The catalogue is the whole organization's: whoever sees it sees
all of it, and changing it needs an organization-wide grant."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.specs import PRODUCT_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageProducts,
    CanView,
)
from app.modules.inventory.schemas.products import (
    Barcode,
    ProductCreate,
    ProductListItem,
    ProductRead,
    ProductUpdate,
)
from app.modules.inventory.services.products import ProductService
from app.modules.inventory.services.views import ProductViews
from app.modules.organizations.interface import RecordStatus
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/products", tags=TAGS)
list_query = ListQueryDependency(PRODUCT_SPEC)
ITEM = "/{product_id}"


@router.get("", name="inventory_list_products", openapi_extra=list_query.openapi_extra)
async def list_products(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ProductListItem]:
    page = await ProductService(session, access).page(query)
    return listed(page, await ProductViews(session, access).list_items(page.items))


@router.post(
    "",
    name="inventory_create_product",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_product(
    payload: ProductCreate,
    session: DbSession,
    access: CanManageProducts,
    request: Request,
    response: Response,
) -> ProductRead:
    product = await ProductService(session, access).create(payload)
    set_location(request, response, "inventory_get_product", product_id=product.id)
    return await ProductViews(session, access).read(product)


# Before the product's own route, which would take "by-barcode" for an id.
@router.get("/by-barcode", name="inventory_get_product_by_barcode")
async def get_product_by_barcode(
    session: DbSession,
    access: CanView,
    code: Annotated[Barcode, Query(description="Exactly what the scanner read")],
) -> ProductRead:
    """`404` when no product has it. One out of use is found too, with its status."""
    product = await ProductService(session, access).by_barcode(code)
    return await ProductViews(session, access).read(product)


@router.get(ITEM, name="inventory_get_product")
async def get_product(product_id: uuid.UUID, session: DbSession, access: CanView) -> ProductRead:
    product = await ProductService(session, access).get(product_id)
    return await ProductViews(session, access).read(product)


@router.patch(ITEM, name="inventory_update_product", responses=CONFLICT_RESPONSES)
async def update_product(
    product_id: uuid.UUID, payload: ProductUpdate, session: DbSession, access: CanManageProducts
) -> ProductRead:
    """`specifications`, when sent, are all of them: those left out are deleted."""
    product = await ProductService(session, access).update(product_id, payload)
    return await ProductViews(session, access).read(product)


@router.delete(
    ITEM,
    name="inventory_delete_product",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_product(
    product_id: uuid.UUID, session: DbSession, access: CanManageProducts
) -> None:
    """One entered by mistake. `409 record_in_use` once anything refers to it, or documents are
    linked to it."""
    await ProductService(session, access).delete(product_id)


@router.post(
    f"{ITEM}/actions/activate", name="inventory_activate_product", responses=CONFLICT_RESPONSES
)
async def activate_product(
    product_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageProducts
) -> ProductRead:
    service = ProductService(session, access)
    product = await service.set_status(product_id, RecordStatus.ACTIVE, payload.version)
    return await ProductViews(session, access).read(product)


@router.post(
    f"{ITEM}/actions/deactivate", name="inventory_deactivate_product", responses=CONFLICT_RESPONSES
)
async def deactivate_product(
    product_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageProducts
) -> ProductRead:
    """It can't be chosen for anything new, and what names it keeps it."""
    service = ProductService(session, access)
    product = await service.set_status(product_id, RecordStatus.INACTIVE, payload.version)
    return await ProductViews(session, access).read(product)
