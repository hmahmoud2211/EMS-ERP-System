"""Emergency contacts (D-100): somebody else's personal data, so the audit trail has no values."""

import json
import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.schemas.personal import MAX_EMERGENCY_CONTACTS
from app.modules.employees.tests.endpoints import CONTACTS
from app.modules.employees.tests.profiles import CONTACT, ProfileRecords
from app.shared.models.audit import AuditEvent
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


class Contacts:
    """The employee's contacts, through the API. They start without any."""

    def __init__(self, client: httpx.AsyncClient, caller: Caller, employee_id: uuid.UUID) -> None:
        self.client = client
        self.headers = caller.headers
        self.url = CONTACTS.format(parent=employee_id)

    async def all(self) -> list[dict[str, Any]]:
        response = await self.client.get(self.url, headers=self.headers)
        assert response.status_code == 200, response.text
        items: list[dict[str, Any]] = response.json()["items"]
        return items

    async def add(self, **changes: Any) -> httpx.Response:
        return await self.client.post(self.url, headers=self.headers, json=CONTACT | changes)


@pytest.fixture
def contacts(client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords) -> Contacts:
    return Contacts(client, hr, profile_a.employee_id)


async def test_they_stay_in_the_order_they_were_added(contacts: Contacts) -> None:
    assert await contacts.all() == []
    added = [(await contacts.add(name=f"Synthetic {name}")).json() for name in ("Zed", "Abe")]
    assert await contacts.all() == added
    assert (added[0]["name"], added[0]["version"]) == ("Synthetic Zed", 1)


async def test_there_are_five_at_most(contacts: Contacts) -> None:
    for _ in range(MAX_EMERGENCY_CONTACTS):
        last = await contacts.add()
        assert last.status_code == 201, last.text
    refused = (409, "employees.too_many_emergency_contacts")
    assert error_code(await contacts.add()) == refused

    url = f"{contacts.url}/{last.json()['id']}"
    assert (await contacts.client.delete(url, headers=contacts.headers)).status_code == 204
    assert (await contacts.add()).status_code == 201


async def test_a_change_keeps_the_rest(contacts: Contacts) -> None:
    record = (await contacts.add(other_phone="+20 100 000 0006")).json()
    url = f"{contacts.url}/{record['id']}"

    async def edit(version: int, **changes: Any) -> httpx.Response:
        body = changes | {"version": version}
        return await contacts.client.patch(url, headers=contacts.headers, json=body)

    changed = (await edit(1, relationship="spouse", other_phone=None)).json()
    expected = record | {"relationship": "spouse", "other_phone": None, "version": 2}
    assert changed | {"updated_at": record["updated_at"]} == expected
    assert error_code(await edit(1, name="Synthetic")) == (409, "version_conflict")
    missing = await edit(2, name=None, phone=None, relationship=None)
    fields = {"name", "phone", "relationship"}
    assert field_errors(missing) == {(field, "required") for field in fields}


async def test_a_contact_has_a_name_a_relationship_and_a_phone(contacts: Contacts) -> None:
    refused = await contacts.add(name=" ", relationship="neighbour", phone="none")
    assert error_code(refused) == (422, "validation_error")
    assert {field for field, _ in field_errors(refused)} == {"name", "relationship", "phone"}


async def test_the_audit_trail_has_no_values(contacts: Contacts, db_session: AsyncSession) -> None:
    record = (await contacts.add()).json()
    url = f"{contacts.url}/{record['id']}"
    body = {"version": 1, "name": "Synthetic Aunt", "relationship": "other"}
    await contacts.client.patch(url, headers=contacts.headers, json=body)
    await contacts.client.delete(url, headers=contacts.headers)

    statement = select(AuditEvent).where(AuditEvent.entity_id == uuid.UUID(record["id"]))
    events = (await db_session.execute(statement)).scalars().all()
    actions = {event.action.rpartition(".")[2] for event in events}
    assert actions == {"created", "updated", "deleted"}
    recorded = json.dumps([event.changes for event in events], default=str)
    for value in ("Synthetic Parent", "Synthetic Aunt", CONTACT["phone"], "parent"):
        assert value not in recorded
