"""Customers: `/customers` (D-121). The scope of the caller's permission says whose."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.crm.repositories.specs import CUSTOMER_SPEC
from app.modules.crm.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CreateDesk,
    DeleteDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.crm.schemas.customers import (
    CustomerCreate,
    CustomerListItem,
    CustomerRead,
    CustomerUpdate,
)
from app.modules.crm.services.customers import CustomerService
from app.modules.crm.services.views import CustomerViews
from app.modules.organizations.interface import RecordStatus
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/customers", tags=TAGS)
list_query = ListQueryDependency(CUSTOMER_SPEC)
ITEM = "/{customer_id}"


@router.get("", name="crm_list_customers", openapi_extra=list_query.openapi_extra)
async def list_customers(
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[CustomerListItem]:
    page = await desk.customers.page(query)
    return listed(page, await CustomerViews(desk).list_items(page.items))


@router.post(
    "",
    name="crm_create_customer",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_customer(
    payload: CustomerCreate,
    desk: CreateDesk,
    request: Request,
    response: Response,
) -> CustomerRead:
    """`409 crm.customer_exists` names the customer that has this name already, also one that the
    caller doesn't see. Whoever is sure that they are two sends `allow_same_name`."""
    customer = await CustomerService(desk).create(payload)
    set_location(request, response, "crm_get_customer", customer_id=customer.id)
    return await CustomerViews(desk).read(customer)


@router.get(ITEM, name="crm_get_customer")
async def get_customer(customer_id: uuid.UUID, desk: ViewDesk) -> CustomerRead:
    return await CustomerViews(desk).read(await desk.customers.to_read(customer_id))


@router.patch(ITEM, name="crm_update_customer", responses=CONFLICT_RESPONSES)
async def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    desk: UpdateDesk,
) -> CustomerRead:
    """Another account manager must be somebody whose customers the caller may change."""
    customer = await CustomerService(desk).update(customer_id, payload)
    return await CustomerViews(desk).read(customer)


@router.delete(
    ITEM,
    name="crm_delete_customer",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_customer(customer_id: uuid.UUID, desk: DeleteDesk) -> None:
    """One entered by mistake, with its contacts and ratings. `409 record_in_use` once anything
    else names it."""
    await CustomerService(desk).delete(customer_id)


@router.post(f"{ITEM}/actions/activate", name="crm_activate_customer", responses=CONFLICT_RESPONSES)
async def activate_customer(
    customer_id: uuid.UUID,
    payload: ActionRequest,
    desk: UpdateDesk,
) -> CustomerRead:
    customer = await CustomerService(desk).set_status(
        customer_id, RecordStatus.ACTIVE, payload.version
    )
    return await CustomerViews(desk).read(customer)


@router.post(
    f"{ITEM}/actions/deactivate", name="crm_deactivate_customer", responses=CONFLICT_RESPONSES
)
async def deactivate_customer(
    customer_id: uuid.UUID,
    payload: ActionRequest,
    desk: UpdateDesk,
) -> CustomerRead:
    """It can't be chosen for anything new, and what it has stays."""
    customer = await CustomerService(desk).set_status(
        customer_id, RecordStatus.INACTIVE, payload.version
    )
    return await CustomerViews(desk).read(customer)
