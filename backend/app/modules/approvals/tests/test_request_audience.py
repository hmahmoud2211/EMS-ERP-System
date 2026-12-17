"""Request types for one department (D-111): whom they are offered to, and when that is asked."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.models import RequestType
from app.modules.approvals.tests.requests import VALUES, decide_latest, kind_of_request
from app.modules.approvals.tests.support import Person, Staff, caller
from app.modules.organizations.interface import Department, RecordStatus
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

TYPES = "/api/v1/request-types"
CATALOG = "/api/v1/request-catalog"
REQUESTS = "/api/v1/generic-requests"


@pytest.fixture
async def admin(grants: GrantTable, staff: Staff, org_a: AccessRecords) -> Caller:
    person = await staff.person()
    codes = (permissions.WORKFLOWS_VIEW, permissions.REQUEST_TYPES_MANAGE)
    return caller(grants, org_a.organization_id, person, *codes)


class Offer:
    """What a department, with one under it and one beside it, can ask for."""

    def __init__(
        self, client: httpx.AsyncClient, staff: Staff, grants: GrantTable, approver: Person
    ) -> None:
        self.client, self.staff, self.grants, self.approver = client, staff, grants, approver

    async def person(self, department_id: uuid.UUID) -> Caller:
        person = await self.staff.person(department_id=department_id)
        await self.staff.session.commit()
        organization_id = self.staff.records.organization_id
        return caller(self.grants, organization_id, person, permissions.REQUESTS_CREATE)

    async def kind(self, department_id: uuid.UUID | None = None) -> uuid.UUID:
        return await kind_of_request(
            self.staff.session,
            self.staff.records.organization_id,
            self.approver,
            department_id=department_id,
        )

    async def catalog(self, who: Caller) -> list[str]:
        response = await self.client.get(CATALOG, headers=who.headers)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]

    async def create(self, who: Caller, type_id: uuid.UUID) -> httpx.Response:
        body = {"request_type_id": str(type_id), "values": VALUES}
        return await self.client.post(REQUESTS, headers=who.headers, json=body)

    async def submit(self, who: Caller, request_id: str) -> httpx.Response:
        url = f"{REQUESTS}/{request_id}"
        version = (await self.client.get(url, headers=who.headers)).json()["version"]
        return await self.client.post(
            f"{url}/actions/submit", headers=who.headers, json={"version": version}
        )

    async def give_to(self, type_id: uuid.UUID, department_id: uuid.UUID | None) -> None:
        kind = await self.staff.session.get_one(RequestType, type_id)
        kind.department_id = department_id
        await self.staff.session.commit()


@pytest.fixture
async def offer(client: httpx.AsyncClient, staff: Staff, grants: GrantTable) -> Offer:
    return Offer(client, staff, grants, await staff.person())


async def test_a_type_is_offered_to_its_department_and_those_under_it(
    offer: Offer, staff: Staff
) -> None:
    department = await staff.department()
    under, beside = await staff.department(department), await staff.department()
    for_all, for_some = await offer.kind(), await offer.kind(department)
    above = staff.records.department_id
    for of, may in ((department, True), (under, True), (beside, False), (above, False)):
        who = await offer.person(of)
        assert str(for_all) in await offer.catalog(who)
        assert (str(for_some) in await offer.catalog(who)) is may
        form = await offer.client.get(f"{CATALOG}/{for_some}", headers=who.headers)
        assert form.status_code == (200 if may else 404)
        created = await offer.create(who, for_some)
        if may:
            assert created.status_code == 201, created.text
        else:
            assert error_code(created) == (409, "approvals.request_type_unavailable")


async def test_whoever_works_nowhere_is_offered_what_everybody_is(
    offer: Offer, staff: Staff, grants: GrantTable, org_a: AccessRecords
) -> None:
    for_all, _ = await offer.kind(), await offer.kind(staff.records.department_id)
    nobody = Person(org_a.user_id, uuid.uuid7())  # An account, and no employee.
    who = caller(grants, org_a.organization_id, nobody, permissions.REQUESTS_CREATE)
    assert await offer.catalog(who) == [str(for_all)]


async def test_a_draft_is_asked_again_when_it_is_sent_and_a_returned_one_is_not(
    db_session: AsyncSession, offer: Offer, staff: Staff, grants: GrantTable, org_a: AccessRecords
) -> None:
    here, other = await staff.department(), await staff.department()
    type_id = await offer.kind(here)
    who = await offer.person(here)
    draft, sent = [(await offer.create(who, type_id)).json()["id"] for _ in range(2)]
    assert (await offer.submit(who, sent)).status_code == 200
    deciding = caller(grants, org_a.organization_id, offer.approver, permissions.TASKS_ACT)
    returned = await decide_latest(offer.client, db_session, offer.approver, deciding, "return")
    assert returned.status_code == 200, returned.text
    await offer.give_to(type_id, other)
    refused = await offer.submit(who, draft)
    assert error_code(refused) == (409, "approvals.request_type_unavailable")
    again = await offer.submit(who, sent)
    assert again.status_code == 200, again.text


async def test_whom_it_is_for_is_set_with_the_type(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    offer: Offer,
    staff: Staff,
    org_b: AccessRecords,
    admin: Caller,
) -> None:
    type_id, _ = await offer.kind(), await offer.kind()
    url = f"{TYPES}/{type_id}"
    here, closed_id = await staff.department(), await staff.department()
    closed = await db_session.get_one(Department, closed_id)
    closed.status = RecordStatus.INACTIVE
    theirs = org_b.department_id
    await db_session.commit()

    async def change(version: int, **values: Any) -> httpx.Response:
        return await client.patch(url, headers=admin.headers, json={"version": version} | values)

    for department_id, code in (
        (closed_id, "inactive_reference"),
        (theirs, "invalid_reference"),
    ):
        refused = await change(1, department_id=str(department_id))
        assert field_errors(refused) == {("department_id", code)}
        original = (await client.get(url, headers=admin.headers)).json()
        body = {
            "code": "synthetic_other",
            "name_en": "Synthetic",
            "form_definition_id": original["form_definition_id"],
            "workflow_definition_id": original["workflow_definition_id"],
            "department_id": str(department_id),
        }
        refused = await client.post(TYPES, headers=admin.headers, json=body)
        assert field_errors(refused) == {("department_id", code)}
    moved = await change(1, department_id=str(here))
    assert moved.status_code == 200, moved.text
    assert moved.json()["department_id"] == str(here)
    listed = await client.get(TYPES, headers=admin.headers, params={"department_id": str(here)})
    assert [item["id"] for item in listed.json()["items"]] == [str(type_id)]
    # Its department may close since, which doesn't keep the rest from being changed.
    (await db_session.get_one(Department, here)).status = RecordStatus.INACTIVE
    await db_session.commit()
    renamed = await change(2, name_en="Synthetic name", department_id=str(here))
    assert renamed.status_code == 200, renamed.text
    everybodys = await change(3, department_id=None)
    assert everybodys.json()["department_id"] is None
