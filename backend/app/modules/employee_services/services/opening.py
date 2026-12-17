"""An approved request for a service becomes an order for the department that does it (D-111).

The outbox calls this after the approval, at least once. It does nothing for a request whose type is
no service's, or while the organization has the module off.
"""

import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import GENERIC_REQUEST, InstanceChanged, sent_request
from app.modules.employee_services.enums import OrderStatus
from app.modules.employee_services.events import ORDER_OPENED, OrderChanged
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.permissions import MODULE_ID
from app.modules.employee_services.repositories.orders import OrderRepository
from app.modules.organizations.interface import Organization
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.outbox import Event, emit


class OrderOpener:
    """The handler of `approvals.instance.approved`."""

    def __init__(self, registry: ModuleRegistry) -> None:
        self.registry = registry

    async def __call__(self, session: AsyncSession, event: Event[InstanceChanged]) -> None:
        organization_id, approved = event.organization_id, event.payload
        if organization_id is None or approved.entity_type != GENERIC_REQUEST:
            return
        if not await self._is_on(session, organization_id):
            return
        request = await sent_request(session, organization_id, approved.entity_id)
        orders = OrderRepository(session, organization_id)
        if request is None or await orders.any(ServiceOrder.generic_request_id == request.id):
            return
        services = RecordRepository(session, EmployeeService, organization_id)
        service = await services.one(
            EmployeeService.active, EmployeeService.request_type_id == request.request_type_id
        )
        if service is None:
            return
        order = ServiceOrder(
            id=uuid.uuid7(),
            organization_id=organization_id,
            employee_service_id=service.id,
            generic_request_id=request.id,
            number=request.number,
            requester_user_id=request.requester_user_id,
            department_id=service.department_id,
            status=OrderStatus.OPEN,
            due_on=await _due_on(session, organization_id, event.occurred_at, service.target_days),
        )
        session.add(order)
        await session.flush()
        await emit(
            session,
            ORDER_OPENED,
            OrderChanged(service_order_id=order.id, status=OrderStatus.OPEN),
            aggregate_id=order.id,
            organization_id=organization_id,
        )

    async def _is_on(self, session: AsyncSession, organization_id: uuid.UUID) -> bool:
        source = ConfigurationSource(
            self.registry.feature_flags, self.registry.configuration_reader
        )
        current = await source.for_organization(session, organization_id)
        return current.module_enabled(MODULE_ID)


async def _due_on(
    session: AsyncSession, organization_id: uuid.UUID, approved_at: datetime, days: int | None
) -> date | None:
    """Counted from the day of the approval, where the organization is."""
    if days is None:
        return None
    organization = await session.get_one(Organization, organization_id)
    approved_on = approved_at.astimezone(ZoneInfo(organization.timezone)).date()
    return approved_on + timedelta(days=days)
