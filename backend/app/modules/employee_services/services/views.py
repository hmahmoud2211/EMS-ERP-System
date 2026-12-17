"""Builds the read models of services and their orders, with a fixed number of queries per page
(D-111)."""

import uuid
from collections.abc import Collection
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.approvals.interface import generic_types, request_contents
from app.modules.employee_services.enums import PENDING, OrderStatus, ServiceCategory
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.permissions import FULFIL
from app.modules.employee_services.repositories.orders import OrderRepository
from app.modules.employee_services.schemas.catalogue import (
    EmployeeServiceRead,
    EmployeeServiceSummary,
    OfferedService,
)
from app.modules.employee_services.schemas.orders import OrderListItem, OrderRead, OwnOrderRead
from app.modules.organizations.interface import Department, DepartmentSummary, find_all
from app.modules.users.interface import user_summaries
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.files import FileRead
from app.shared.services.files.attachments import files_of_each
from app.shared.services.files.papers import file_owner
from app.shared.services.records import found
from app.shared.services.scope import OrgScope


class ServiceViews:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def _summaries(
        self, services: Collection[EmployeeService]
    ) -> dict[uuid.UUID, EmployeeServiceSummary]:
        types = await generic_types(
            self.session, self.organization_id, {each.request_type_id for each in services}
        )
        return {
            each.id: EmployeeServiceSummary(
                id=each.id,
                category=ServiceCategory(each.category),
                request_type=types[each.request_type_id],
            )
            for each in services
        }

    async def _departments(self, ids: Collection[uuid.UUID]) -> dict[uuid.UUID, DepartmentSummary]:
        departments = await find_all(self.session, self.organization_id, Department, ids)
        return {key: DepartmentSummary.model_validate(each) for key, each in departments.items()}

    async def offered(self, services: Collection[EmployeeService]) -> list[OfferedService]:
        summaries = await self._summaries(services)
        return [
            OfferedService(**summaries[each.id].model_dump(), target_days=each.target_days)
            for each in services
        ]

    async def services(self, services: Collection[EmployeeService]) -> list[EmployeeServiceRead]:
        departments = await self._departments({each.department_id for each in services})
        return [
            EmployeeServiceRead(
                **offered.model_dump(),
                department=departments[each.department_id],
                active=each.active,
                version=each.version,
                created_at=each.created_at,
                updated_at=each.updated_at,
            )
            for each, offered in zip(services, await self.offered(services), strict=True)
        ]

    async def list_items(self, orders: Collection[ServiceOrder]) -> list[OrderListItem]:
        repository = RecordRepository(self.session, EmployeeService, self.organization_id)
        services = await repository.among({each.employee_service_id for each in orders})
        summaries = await self._summaries(services.values())
        departments = await self._departments({each.department_id for each in orders})
        accounts = {each.requester_user_id for each in orders}
        accounts |= {each.assignee_user_id for each in orders if each.assignee_user_id}
        people = await user_summaries(self.session, accounts)
        return [
            OrderListItem(
                id=each.id,
                number=each.number,
                generic_request_id=each.generic_request_id,
                service=summaries[each.employee_service_id],
                department=departments[each.department_id],
                status=OrderStatus(each.status),
                assignee=people.get(each.assignee_user_id) if each.assignee_user_id else None,
                due_on=each.due_on,
                closed_at=each.closed_at,
                version=each.version,
                created_at=each.created_at,
                updated_at=each.updated_at,
                requester=people.get(each.requester_user_id),
            )
            for each in orders
        ]

    async def own(self, orders: Collection[ServiceOrder]) -> list[OwnOrderRead]:
        results = await self._results(orders)
        return [
            OwnOrderRead(**item.model_dump(exclude={"requester"}), **results[order.id])
            for order, item in zip(orders, await self.list_items(orders), strict=True)
        ]

    async def read(self, order: ServiceOrder, access: AccessContext) -> OrderRead:
        [item] = await self.list_items([order])
        contents = await request_contents(
            self.session, self.organization_id, order.generic_request_id
        )
        return OrderRead(
            **item.model_dump(),
            **(await self._results([order]))[order.id],
            request=found(contents),
            can_fulfil=await self._can_fulfil(order, access),
        )

    async def _results(self, orders: Collection[ServiceOrder]) -> dict[uuid.UUID, dict[str, Any]]:
        files = await files_of_each(self.session, [file_owner(order) for order in orders])
        return {
            order.id: {
                "note": order.note,
                "files": [FileRead.model_validate(file) for file in files.get(order.id, [])],
            }
            for order in orders
        }

    async def _can_fulfil(self, order: ServiceOrder, access: AccessContext) -> bool:
        if order.status not in PENDING or order.requester_user_id == access.principal.user_id:
            return False
        grant = await access.grant_for(FULFIL)
        if grant is None:
            return False
        scope = OrgScope(self.organization_id, grant.scope, grant.reach)
        orders = OrderRepository(self.session, self.organization_id)
        return await orders.in_scope(scope, ServiceOrder.id == order.id) is not None
