"""Events the employee services module records in the outbox (D-087, D-111). Ids only."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.modules.employee_services.enums import OrderStatus
from app.shared.services.outbox import EventType


class OrderChanged(BaseModel):
    service_order_id: uuid.UUID
    status: OrderStatus


ORDER_OPENED: Final = EventType("employee_services.order.opened", OrderChanged)
ORDER_CLOSED: Final = EventType("employee_services.order.closed", OrderChanged)

EVENT_TYPES: Final = (ORDER_OPENED, ORDER_CLOSED)
