"""What departments do for employees on request (D-111): taking an order, doing it, or saying why
it can't be done. Whoever asked reads their own, with no permission, and never does it themselves.
"""

import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.employee_services.enums import ORDER, OrderStatus
from app.modules.employee_services.events import ORDER_CLOSED, OrderChanged
from app.modules.employee_services.exceptions import ServiceError, service_error
from app.modules.employee_services.models import ServiceOrder
from app.modules.employee_services.repositories.orders import OrderRepository
from app.modules.employee_services.schemas.orders import OrderComplete, OrderDecline
from app.modules.employee_services.services.files import RESULT
from app.shared.services.files.papers import take_files
from app.shared.services.outbox import emit
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class OrderService:
    def __init__(self, session: AsyncSession, access: AccessContext, now: datetime) -> None:
        self.session = session
        self.access = access
        self.user_id = access.principal.user_id
        self.now = now
        self.orders = OrderRepository(session, access.organization_id)

    async def start(self, order_id: uuid.UUID, version: int) -> ServiceOrder:
        """The caller does it from now on, in place of whoever had it."""
        order = await self._to_do(order_id, version)
        if order.status != OrderStatus.IN_PROGRESS or order.assignee_user_id == self.user_id:
            order.status = ORDER.target("start", order.status)
        order.assignee_user_id = self.user_id
        return await self._committed(order)

    async def complete(self, order_id: uuid.UUID, payload: OrderComplete) -> ServiceOrder:
        order = await self._to_do(order_id, payload.version)
        return await self._close(order, "complete", payload.note, payload.file_ids)

    async def decline(self, order_id: uuid.UUID, payload: OrderDecline) -> ServiceOrder:
        order = await self._to_do(order_id, payload.version)
        return await self._close(order, "decline", payload.note)

    async def _to_do(self, order_id: uuid.UUID, version: int) -> ServiceOrder:
        order = found(
            await self.orders.in_scope(self.access.scope, ServiceOrder.id == order_id, lock=True)
        )
        if order.requester_user_id == self.user_id:
            raise service_error(ServiceError.OWN_ORDER)
        ensure_version(order.version, version)
        return order

    async def _close(
        self,
        order: ServiceOrder,
        action: str,
        note: str | None,
        file_ids: Collection[uuid.UUID] = (),
    ) -> ServiceOrder:
        status = ORDER.target(action, order.status)
        if file_ids:
            await take_files(
                self.session,
                order,
                "file_ids",
                file_ids,
                purpose=RESULT,
                uploaded_by=self.user_id,
            )
        order.status, order.note, order.closed_at = status, note, self.now
        order.assignee_user_id = self.user_id
        await emit(
            self.session,
            ORDER_CLOSED,
            OrderChanged(service_order_id=order.id, status=status),
            aggregate_id=order.id,
            organization_id=order.organization_id,
        )
        return await self._committed(order)

    async def _committed(self, order: ServiceOrder) -> ServiceOrder:
        order_id = order.id
        await self.session.commit()
        return found(await self.orders.get(order_id))


async def own_order(
    session: AsyncSession, organization_id: uuid.UUID, user_id: uuid.UUID, order_id: uuid.UUID
) -> ServiceOrder:
    order = await OrderRepository(session, organization_id).get(order_id)
    if order is None or order.requester_user_id != user_id:
        raise AppError(ErrorCode.NOT_FOUND)
    return order
