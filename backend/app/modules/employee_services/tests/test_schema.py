"""Database rules of employee services (DATABASE_SCHEMA §24, D-111)."""

import uuid
from typing import Any

import pytest

from app.modules.calendar.tests.support import Agenda
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.services import catalogue
from app.modules.employee_services.tests.endpoints import (
    CLOSED,
    ServiceRecords,
    service_records,
)
from tests.support.constraints import insert, schema_names, violated_constraint


def service(of: Agenda, records: ServiceRecords, **values: Any) -> EmployeeService:
    terms = {
        "request_type_id": records.request_type_id,
        "category": "other",
        "department_id": records.department_id,
    }
    return EmployeeService(id=uuid.uuid7(), organization_id=of.organization_id, **(terms | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"category": "lost"}, "category"),
        ({"target_days": -1}, "target_days_range"),
        ({"target_days": 366}, "target_days_range"),
    ],
)
async def test_service_rules(agenda: Agenda, values: dict[str, Any], constraint: str) -> None:
    records = await service_records(agenda)
    violated = await violated_constraint(agenda.session, service(agenda, records, **values))
    assert violated == f"ck_employee_services_{constraint}"


async def test_a_request_type_is_one_service(agenda: Agenda) -> None:
    records = await service_records(agenda)
    await insert(agenda.session, service(agenda, records, target_days=0))
    violated = await violated_constraint(agenda.session, service(agenda, records))
    assert violated == "uq_employee_services_organization_id_request_type_id"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "lost"}, "status"),
        ({"status": "in_progress"}, "assignee_matches"),
        ({"status": "done", "assigned": True}, "closed_at_matches"),
        ({"assigned": True}, "assignee_matches"),
        (CLOSED, "closed_at_matches"),
        ({"status": "declined", "assigned": True} | CLOSED, "declined_says_why"),
        ({"note": "x" * 2001}, "note_length"),
    ],
)
async def test_order_rules(agenda: Agenda, values: dict[str, Any], constraint: str) -> None:
    records = await service_records(agenda)
    order = await agenda.session.get_one(ServiceOrder, records.order_id)
    terms = {name: value for name, value in values.items() if name != "assigned"}
    if "assigned" in values:
        terms["assignee_user_id"] = records.person.user_id
    again = ServiceOrder(
        **{
            "id": uuid.uuid7(),
            "organization_id": agenda.organization_id,
            "employee_service_id": order.employee_service_id,
            "generic_request_id": order.generic_request_id,
            "number": order.number,
            "requester_user_id": order.requester_user_id,
            "department_id": order.department_id,
            "status": "open",
        }
        | terms
    )
    violated = await violated_constraint(agenda.session, again)
    # The second status that isn't one also has nobody who does it.
    assert violated in {
        f"ck_service_orders_{constraint}",
        "ck_service_orders_assignee_matches" if constraint == "status" else "",
    }


async def test_a_request_is_one_order(agenda: Agenda) -> None:
    records = await service_records(agenda)
    order = await agenda.session.get_one(ServiceOrder, records.order_id)
    again = ServiceOrder(
        id=uuid.uuid7(),
        organization_id=agenda.organization_id,
        employee_service_id=order.employee_service_id,
        generic_request_id=order.generic_request_id,
        number=order.number,
        requester_user_id=order.requester_user_id,
        department_id=order.department_id,
    )
    violated = await violated_constraint(agenda.session, again)
    assert violated == "uq_service_orders_organization_id_generic_request_id"


async def test_everything_belongs_to_one_organization(agenda: Agenda, elsewhere: Agenda) -> None:
    here, there = await service_records(agenda), await service_records(elsewhere)
    for foreign in (
        service(agenda, here, request_type_id=there.request_type_id),
        service(agenda, here, department_id=there.department_id),
    ):
        assert (await violated_constraint(agenda.session, foreign)).startswith("fk_")


def test_every_mapped_constraint_exists() -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(catalogue._ONE_PER_TYPE) <= schema_names()
