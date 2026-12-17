"""What departments do for employees on request: `/service-orders` (D-111). The scope of the
caller's permission says which departments'."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.employee_services.models import ServiceOrder
from app.modules.employee_services.repositories.orders import OrderRepository
from app.modules.employee_services.repositories.specs import ORDER_SPEC
from app.modules.employee_services.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanFulfil,
    CanView,
    Now,
)
from app.modules.employee_services.schemas.orders import (
    OrderComplete,
    OrderDecline,
    OrderListItem,
    OrderRead,
)
from app.modules.employee_services.services.orders import OrderService
from app.modules.employee_services.services.views import ServiceViews
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/service-orders", tags=TAGS)
list_query = ListQueryDependency(ORDER_SPEC)
ITEM = "/{service_order_id}"


@router.get("", name="employee_services_list_orders", openapi_extra=list_query.openapi_extra)
async def list_orders(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[OrderListItem]:
    page = await OrderRepository(session, access.organization_id).page_in(access.scope, query)
    return listed(page, await ServiceViews(session, access.organization_id).list_items(page.items))


@router.get(ITEM, name="employee_services_get_order")
async def get_order(service_order_id: uuid.UUID, session: DbSession, access: CanView) -> OrderRead:
    """With the request as it was filled in."""
    orders = OrderRepository(session, access.organization_id)
    order = found(await orders.in_scope(access.scope, ServiceOrder.id == service_order_id))
    return await ServiceViews(session, access.organization_id).read(order, access)


@router.post(
    f"{ITEM}/actions/start", name="employee_services_start_order", responses=CONFLICT_RESPONSES
)
async def start_order(
    service_order_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanFulfil,
    now: Now,
) -> OrderRead:
    """The caller does it, in place of whoever had it. `403 employee_services.own_order` for what
    they asked for themselves, here and below."""
    order = await OrderService(session, access, now).start(service_order_id, payload.version)
    return await ServiceViews(session, access.organization_id).read(order, access)


@router.post(
    f"{ITEM}/actions/complete",
    name="employee_services_complete_order",
    responses=CONFLICT_RESPONSES,
)
async def complete_order(
    service_order_id: uuid.UUID,
    payload: OrderComplete,
    session: DbSession,
    access: CanFulfil,
    now: Now,
) -> OrderRead:
    """For good, and whoever asked is told. They can open the files and read the note."""
    order = await OrderService(session, access, now).complete(service_order_id, payload)
    return await ServiceViews(session, access.organization_id).read(order, access)


@router.post(
    f"{ITEM}/actions/decline",
    name="employee_services_decline_order",
    responses=CONFLICT_RESPONSES,
)
async def decline_order(
    service_order_id: uuid.UUID,
    payload: OrderDecline,
    session: DbSession,
    access: CanFulfil,
    now: Now,
) -> OrderRead:
    """For good, and whoever asked is told. The note says why."""
    order = await OrderService(session, access, now).decline(service_order_id, payload)
    return await ServiceViews(session, access.organization_id).read(order, access)
