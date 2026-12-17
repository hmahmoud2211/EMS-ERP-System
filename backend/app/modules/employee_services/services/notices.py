"""Whom employee services tell (D-091, D-111), besides what the approval engine does: those who can
do a new order, and whoever asked once it is done or declined. The note is in the app, not in the
message: it may be about anything.
"""

import uuid
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import permission_holders, permission_holders_among
from app.modules.approvals.interface import GENERIC_REQUEST
from app.modules.employee_services.enums import OrderStatus
from app.modules.employee_services.events import ORDER_CLOSED, ORDER_OPENED, OrderChanged
from app.modules.employee_services.models import SERVICE_ORDER, ServiceOrder
from app.modules.employee_services.permissions import FULFIL
from app.modules.employee_services.repositories.orders import OrderRepository
from app.modules.employees.interface import accounts_in
from app.modules.organizations.interface import Department
from app.shared.services.notification_types import Describe, NotificationMessage, NotificationType
from app.shared.services.outbox import Event


async def _order(session: AsyncSession, event: Event[OrderChanged]) -> ServiceOrder | None:
    """Unless it has moved on meanwhile."""
    if event.organization_id is None:
        return None
    orders = OrderRepository(session, event.organization_id)
    order = await orders.get(event.payload.service_order_id)
    return order if order is not None and order.status == event.payload.status else None


async def _able(session: AsyncSession, order: ServiceOrder) -> set[uuid.UUID]:
    """Those of the department who may do it, or else those who may for the whole organization."""
    department = await session.get_one(Department, order.department_id)
    there = await accounts_in(session, order.organization_id, department.path)
    others = there - {order.requester_user_id}
    able = await permission_holders_among(session, order.organization_id, FULFIL, others)
    if not able:
        able = await permission_holders(session, order.organization_id, FULFIL)
    return set(able) - {order.requester_user_id}


async def _tell_department(
    session: AsyncSession, event: Event[OrderChanged]
) -> NotificationMessage | None:
    order = await _order(session, event)
    if order is None:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset(await _able(session, order)),
        entity_type=SERVICE_ORDER,
        entity_id=order.id,
        params={"number": order.number},
    )


def _tell_requester(status: OrderStatus) -> Describe[OrderChanged]:
    """About their request, which says what became of it."""

    async def describe(
        session: AsyncSession, event: Event[OrderChanged]
    ) -> NotificationMessage | None:
        order = await _order(session, event)
        if order is None or order.status != status:
            return None
        return NotificationMessage(
            recipient_user_ids=frozenset({order.requester_user_id}),
            entity_type=GENERIC_REQUEST,
            entity_id=order.generic_request_id,
            params={"number": order.number},
        )

    return describe


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType(
        "employee_services.order_opened",
        ORDER_OPENED,
        _tell_department,
        link="/employee-services/orders/{id}",
    ),
    *(
        NotificationType(
            f"employee_services.order_{status.value}",
            ORDER_CLOSED,
            _tell_requester(status),
            link="/requests/{id}",
        )
        for status in (OrderStatus.DONE, OrderStatus.DECLINED)
    ),
)
