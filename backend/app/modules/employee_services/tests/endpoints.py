"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The order is the person's, for the department that everybody works in, and nobody has taken it.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from app.modules.approvals.tests.requests import kind_of_request, numbered_request
from app.modules.approvals.tests.support import Person
from app.modules.calendar.tests.support import Agenda
from app.modules.employee_services import permissions
from app.modules.employee_services.enums import OrderStatus
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.tests.support import OFFERED, ORDERS, OWN_ORDERS, SERVICES
from tests.support.api import MEMBER, Endpoint


@dataclass(frozen=True)
class ServiceRecords:
    person: Person
    department_id: uuid.UUID
    service_id: uuid.UUID
    order_id: uuid.UUID
    # One that is no service yet.
    request_type_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ServiceRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(4)]
    return ServiceRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def service_records(
    agenda: Agenda, department_id: uuid.UUID | None = None, **state: Any
) -> ServiceRecords:
    """An order of `department_id`, or else of everybody's department. `state` sets its columns."""
    session, person = agenda.session, await agenda.person()
    keys: dict[str, Any] = {"organization_id": agenda.organization_id}
    does_it = department_id or agenda.records.department_id
    number = f"REQ-{uuid.uuid4().hex[:8]}"
    request_id = await numbered_request(session, agenda.organization_id, person, number)
    used, unused = [await kind_of_request(session, agenda.organization_id) for _ in range(2)]
    service = EmployeeService(
        id=uuid.uuid7(), request_type_id=used, category="other", department_id=does_it, **keys
    )
    order = ServiceOrder(
        id=uuid.uuid7(),
        employee_service_id=service.id,
        generic_request_id=request_id,
        number=number,
        requester_user_id=person.user_id,
        department_id=does_it,
        **({"status": OrderStatus.OPEN} | keys | state),
    )
    records = ServiceRecords(person, does_it, service.id, order.id, unused)
    session.add(service)
    await session.flush()
    session.add(order)
    await session.commit()
    return records


CLOSED: Final[dict[str, Any]] = {"closed_at": datetime(2027, 3, 4, 15, tzinfo=UTC)}

type ServiceEndpoint = Endpoint[ServiceRecords]


def _service(records: ServiceRecords) -> dict[str, Any]:
    return {
        "request_type_id": str(records.request_type_id),
        "category": "documents",
        "department_id": str(records.department_id),
    }


def _unchanged(_: ServiceRecords) -> dict[str, Any]:
    return {"version": 1}


def _why(_: ServiceRecords) -> dict[str, Any]:
    return {"version": 1, "note": "Synthetic reason"}


VIEW, FULFIL = permissions.VIEW, permissions.FULFIL
MANAGE = permissions.CATALOGUE_MANAGE
_SERVICE, _ORDER = f"{SERVICES}/{{id}}", f"{ORDERS}/{{id}}"

ENDPOINTS: Final[list[ServiceEndpoint]] = [
    Endpoint("GET", SERVICES, VIEW, "service"),
    Endpoint("GET", _SERVICE, VIEW, "service"),
    Endpoint("POST", SERVICES, MANAGE, "service", _service),
    Endpoint("PATCH", _SERVICE, MANAGE, "service", _unchanged),
    Endpoint("GET", ORDERS, VIEW, "order"),
    Endpoint("GET", _ORDER, VIEW, "order"),
    Endpoint("POST", f"{_ORDER}/actions/start", FULFIL, "order", _unchanged),
    Endpoint("POST", f"{_ORDER}/actions/complete", FULFIL, "order", _unchanged),
    Endpoint("POST", f"{_ORDER}/actions/decline", FULFIL, "order", _why),
]

# What one can ask for, and what one asked for, need no permission.
OWN_ENDPOINTS: Final[list[ServiceEndpoint]] = [
    Endpoint("GET", OFFERED, MEMBER, "service"),
    Endpoint("GET", OWN_ORDERS, MEMBER, "order"),
    Endpoint("GET", f"{OWN_ORDERS}/{{id}}", MEMBER, "order"),
]
