"""Test support for employee services: what a department does, who asks for it, and what becomes of
it, over the API (D-111).

`Counter.now` is what the module takes for the time: a Thursday in March 2027, 17:00 in Cairo,
unless a test moves it. Everybody joined on 2026-01-04. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final, NamedTuple

import httpx

from app.modules.approvals.tests.requests import VALUES, decide_latest, kind_of_request
from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at
from app.modules.calendar.tests import support as calendar
from app.modules.calendar.tests.support import Agenda
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.permissions import FULFIL, PERMISSIONS, VIEW
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.files import stored_file
from tests.support.jobs import dispatch

MODULES: Final = (*calendar.MODULES, "documents", "employee_services")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
SERVICES: Final = "/api/v1/employee-services"
ORDERS: Final = "/api/v1/service-orders"
OFFERED: Final = "/api/v1/me/employee-services"
OWN_ORDERS: Final = "/api/v1/me/service-orders"
REQUESTS: Final = "/api/v1/generic-requests"


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 3 passes its gate."""
    flag = FeatureFlagDefinition("module.employee_services", default=True)
    registry.feature_flags[flag.key] = flag


class Offered(NamedTuple):
    """A service, by its ids: the record itself expires whenever a request of the API commits."""

    id: uuid.UUID
    request_type_id: uuid.UUID


@dataclass
class Counter:
    client: httpx.AsyncClient
    agenda: Agenda
    registry: ModuleRegistry
    now: datetime = field(default_factory=lambda: at("4 17:00"))

    @property
    def organization_id(self) -> uuid.UUID:
        return self.agenda.organization_id

    @property
    def department_id(self) -> uuid.UUID:
        """Where everybody works unless a test says otherwise."""
        return self.agenda.records.department_id

    def caller(self, person: Caller | Person) -> Caller:
        """A person with no permission at all."""
        if isinstance(person, Caller):
            return person
        return Caller(person.user_id, self.organization_id)

    async def worker(self, department_id: uuid.UUID | None = None) -> Caller:
        """Somebody who does what their department is asked for, and sees no other's."""
        of = department_id or self.department_id
        person = await self.agenda.person(department_id=of)
        reach = await self.agenda.department_reach(of)
        return self.agenda.caller(person, VIEW, FULFIL, scope=DataScope.DEPARTMENT, reach=reach)

    async def kind(self, *approvers: Person, **values: Any) -> uuid.UUID:
        """A request type, raised with a form. Without approvers nobody needs to approve."""
        return await kind_of_request(
            self.agenda.session, self.organization_id, *approvers, **values
        )

    async def service(self, *approvers: Person, **values: Any) -> Offered:
        """Done by everybody's department."""
        defaults: dict[str, Any] = {"category": "documents", "department_id": self.department_id}
        if "request_type_id" not in values:
            defaults["request_type_id"] = await self.kind(*approvers)
        service = EmployeeService(
            id=uuid.uuid7(), organization_id=self.organization_id, **(defaults | values)
        )
        offered = Offered(service.id, service.request_type_id)
        self.agenda.session.add(service)
        await self.agenda.session.commit()
        return offered

    async def get(self, url: str, caller: Caller | Person, **params: Any) -> Any:
        headers = self.caller(caller).headers
        response = await self.client.get(url, headers=headers, params=params)
        assert response.status_code == 200, response.text
        return response.json()

    async def post(self, url: str, caller: Caller | Person, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(url, headers=self.caller(caller).headers, json=body)

    async def drafted(self, person: Person, request_type_id: uuid.UUID) -> dict[str, Any]:
        """Their request of the type, not sent yet."""
        asking = self.agenda.caller(person, "approvals.requests.create")
        body = {"request_type_id": str(request_type_id), "values": VALUES}
        response = await self.post(REQUESTS, asking, body)
        assert response.status_code == 201, response.text
        draft: dict[str, Any] = response.json()
        return draft

    async def sent(self, person: Person, request_type_id: uuid.UUID) -> dict[str, Any]:
        draft = await self.drafted(person, request_type_id)
        asking = self.agenda.caller(person, "approvals.requests.create")
        url = f"{REQUESTS}/{draft['id']}/actions/submit"
        response = await self.post(url, asking, {"version": draft["version"]})
        assert response.status_code == 200, response.text
        request: dict[str, Any] = response.json()
        return request

    async def decide(self, approver: Person, action: str = "approve") -> None:
        caller = self.agenda.caller(approver, "approvals.tasks.act")
        session = self.agenda.session
        response = await decide_latest(self.client, session, approver, caller, action)
        assert response.status_code == 200, response.text

    async def follow(self) -> None:
        """The worker's part, which runs after a request is approved."""
        await dispatch(self.agenda.session, self.registry)

    async def order(
        self, person: Person, service: Offered | None = None, **values: Any
    ) -> dict[str, Any]:
        """What became of their request, as they see it. Nobody had to approve it."""
        service = service or await self.service(**values)
        request = await self.sent(person, service.request_type_id)
        await self.follow()
        found = await self.get(OWN_ORDERS, person, generic_request_id=request["id"])
        [order] = found["items"]
        result: dict[str, Any] = order
        return result

    async def act(
        self, caller: Caller | Person, order: dict[str, Any], action: str, **body: Any
    ) -> httpx.Response:
        url = f"{ORDERS}/{order['id']}/actions/{action}"
        return await self.post(url, caller, {"version": order["version"]} | body)

    async def done(
        self, caller: Caller | Person, order: dict[str, Any], action: str, **body: Any
    ) -> dict[str, Any]:
        """The order after it."""
        response = await self.act(caller, order, action, **body)
        assert response.status_code == 200, response.text
        after: dict[str, Any] = response.json()
        return after

    async def upload(self, by: Caller | Person, purpose: str = "employee_services.result") -> str:
        session = self.agenda.session
        file_id = await stored_file(session, self.organization_id, by.user_id, purpose=purpose)
        await session.commit()
        return str(file_id)

    async def opens(self, reader: Caller | Person, file_id: str) -> bool:
        headers = self.caller(reader).headers
        response = await self.client.get(f"/api/v1/files/{file_id}", headers=headers)
        assert response.status_code in {200, 404}, response.text
        return response.status_code == 200

    async def stored(self, order: dict[str, Any]) -> ServiceOrder:
        return await self.agenda.session.get_one(
            ServiceOrder, uuid.UUID(order["id"]), populate_existing=True
        )
