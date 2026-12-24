"""Who sees and changes purchase orders (D-169).

Whoever sees a purchase request sees its orders, and so does whoever sees the warehouse that an
order is delivered to. Their amounts are for whoever may see suppliers'
prices or makes orders, in the whole organization, and for an order's approvers while they decide.
A change locks the order's approval in progress, the purchase request, and then the order, so orders
for the same request wait for each other.
"""

import uuid

from sqlalchemy import ColumnElement, false, or_, select

from app.modules.approvals.interface import lock_approval, reviews
from app.modules.inventory.interface import in_warehouses
from app.modules.procurement import permissions
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderRevision,
    PurchaseRequest,
)
from app.modules.procurement.services.desk import may
from app.modules.procurement.services.rfq_desk import RfqDesk, ensure_approved
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class OrderDesk:
    def __init__(self, sourcing: RfqDesk) -> None:
        self.sourcing = sourcing
        self.requests = sourcing.requests
        self.session = sourcing.session
        self.registry = sourcing.requests.registry
        self.caller = sourcing.caller
        self.organization_id = sourcing.organization_id
        self.user_id = sourcing.user_id
        self.orders = RecordRepository(self.session, PurchaseOrder, self.organization_id)
        self.lines = RecordRepository(self.session, PurchaseOrderLine, self.organization_id)
        self.revisions = RecordRepository(self.session, PurchaseOrderRevision, self.organization_id)

    async def reached(self, permission: str = permissions.VIEW) -> ColumnElement[bool]:
        scope = await self.requests.scope(permission)
        if scope is None:
            return false()
        requests = select(PurchaseRequest.id).where(
            PurchaseRequest.organization_id == self.organization_id,
            await self.requests.reached(permission),
        )
        return or_(
            PurchaseOrder.purchase_request_id.in_(requests),
            in_warehouses(scope, PurchaseOrder.warehouse_id),
        )

    async def page(self, query: ListQuery) -> Page[PurchaseOrder]:
        return await paginate(self.session, self.orders.scoped(await self.reached()), query)

    async def seen(self, order_id: uuid.UUID) -> PurchaseOrder | None:
        order = await self.orders.one(PurchaseOrder.id == order_id, await self.reached())
        if order is not None or not await self.reviews(order_id):
            return order
        return await self.orders.get(order_id)

    async def reviews(self, order_id: uuid.UUID) -> bool:
        return await reviews(
            self.session, self.organization_id, self.user_id, PURCHASE_ORDER, order_id
        )

    async def sees_prices(self) -> bool:
        return await may(self.caller, permissions.PRICES_VIEW) or await self.may_manage()

    async def may_manage(self) -> bool:
        return await may(self.caller, permissions.ORDERS_CREATE)

    async def to_change(self, order_id: uuid.UUID, version: int | None = None) -> PurchaseOrder:
        """The router checked the grant itself."""
        order = found(await self.orders.get(order_id))
        await lock_approval(self.session, self.organization_id, PURCHASE_ORDER, order_id)
        await self.requests.requests.get(order.purchase_request_id, lock=True)
        order = found(await self.orders.get(order_id, lock=True))
        if version is not None:
            ensure_version(order.version, version)
        return order

    async def check_still_wanted(self, order: PurchaseOrder) -> None:
        ensure_approved(found(await self.requests.requests.get(order.purchase_request_id)))

    async def committed(self, order: PurchaseOrder) -> PurchaseOrder:
        await self.session.commit()
        await self.session.refresh(order)
        return order
