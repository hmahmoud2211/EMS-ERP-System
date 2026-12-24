"""Purchase orders: `/purchase-orders` (D-169)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import ColumnElement

from app.core.database import DbSession
from app.core.permissions import Member, require_membership
from app.modules.procurement import permissions
from app.modules.procurement.models import PurchaseOrder, PurchaseRequest
from app.modules.procurement.repositories.orders import committed_by_currency
from app.modules.procurement.repositories.specs import ORDER_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanView,
    ManageOrders,
    QuotedPrices,
    order_desk,
)
from app.modules.procurement.schemas.orders import (
    CommitmentRead,
    PurchaseOrderCreate,
    PurchaseOrderListItem,
    PurchaseOrderRead,
    PurchaseOrderUpdate,
)
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_making import NewOrders
from app.modules.procurement.services.order_views import order_items, order_read
from app.modules.procurement.services.orders import PurchaseOrders
from app.shared.http import set_location
from app.shared.schemas.money import Money
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/purchase-orders", tags=TAGS)
list_query = ListQueryDependency(ORDER_SPEC)
ITEM = "/{purchase_order_id}"

_IsMember = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]


def _view(session: DbSession, access: CanView, request: Request) -> OrderDesk:
    return order_desk(session, access, request)


def _read(session: DbSession, member: _IsMember, request: Request) -> OrderDesk:
    return order_desk(session, member, request)


ViewOrders = Annotated[OrderDesk, Depends(_view)]
# Approvers read an order without `procurement.view`: its own rules decide.
ReadOrders = Annotated[OrderDesk, Depends(_read)]


@router.get("", name="procurement_list_purchase_orders", openapi_extra=list_query.openapi_extra)
async def list_orders(
    desk: ViewOrders, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[PurchaseOrderListItem]:
    """Those for the purchase requests that the caller's grant reaches."""
    page = await desk.page(query)
    return listed(page, await order_items(desk, page.items, prices=await desk.sees_prices()))


def _committed_for(
    supplier_id: Annotated[uuid.UUID | None, Query()] = None,
    purchase_request_id: Annotated[uuid.UUID | None, Query()] = None,
    department_id: Annotated[uuid.UUID | None, Query()] = None,
    warehouse_id: Annotated[uuid.UUID | None, Query()] = None,
    source_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[ColumnElement[bool]]:
    given = (
        (PurchaseOrder.supplier_id, supplier_id),
        (PurchaseOrder.purchase_request_id, purchase_request_id),
        (PurchaseRequest.department_id, department_id),
        (PurchaseRequest.warehouse_id, warehouse_id),
        (PurchaseRequest.source_id, source_id),
    )
    return [column == value for column, value in given if value is not None]


@router.get("/commitments", name="procurement_get_commitments")
async def get_commitments(
    desk: QuotedPrices, conditions: Annotated[list[ColumnElement[bool]], Depends(_committed_for)]
) -> CommitmentRead:
    """What approved orders commit to and isn't received yet. An order's delivery cost is in it
    until all of the order came. The department, the warehouse, and
    the source are those that the purchase request is for."""
    sums = await committed_by_currency(desk.session, desk.organization_id, conditions)
    return CommitmentRead(items=[Money(amount=amount, currency=code) for code, amount in sums])


@router.post(
    "",
    name="procurement_create_purchase_order",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_order(
    payload: PurchaseOrderCreate, desk: ManageOrders, request: Request, response: Response
) -> PurchaseOrderRead:
    """A draft. `409 procurement.quantity_exceeded` when it orders more than was approved."""
    created = await NewOrders(desk).create(payload)
    set_location(request, response, "procurement_get_purchase_order", purchase_order_id=created.id)
    return await order_read(desk, created)


@router.get(ITEM, name="procurement_get_purchase_order")
async def get_order(purchase_order_id: uuid.UUID, desk: ReadOrders) -> PurchaseOrderRead:
    """Also for its approvers, while they decide."""
    return await order_read(desk, found(await desk.seen(purchase_order_id)))


@router.patch(ITEM, name="procurement_update_purchase_order", responses=CONFLICT_RESPONSES)
async def update_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderUpdate, desk: ManageOrders
) -> PurchaseOrderRead:
    """While it is a draft or returned. Once approved, only its contact, its day, and how it is
    shipped change here (`409 procurement.order_locked`)."""
    return await order_read(desk, await PurchaseOrders(desk).update(purchase_order_id, payload))


@router.delete(
    ITEM,
    name="procurement_delete_purchase_order",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_order(purchase_order_id: uuid.UUID, desk: ManageOrders) -> None:
    """A draft that was never decided on."""
    await PurchaseOrders(desk).delete(purchase_order_id)
