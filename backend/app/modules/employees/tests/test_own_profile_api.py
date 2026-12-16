"""Everyone's own profile (PERMISSIONS §6.2, D-101): what HR keeps about them, to read, and how to
reach them, to change. No permission is needed, and none helps."""

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.security import Principal
from app.modules.access.tests.factories import RoleFactory, assign
from app.modules.employees.models import EmergencyContact
from app.modules.employees.services.employees import EmployeeService
from app.modules.employees.services.own import OwnRecord
from app.modules.employees.tests.api import link_account, linked, set_status
from app.modules.employees.tests.conftest import ALL_PERMISSIONS
from app.modules.employees.tests.endpoints import (
    EMPLOYEES,
    OWN_ENDPOINTS,
    OWN_PROFILE,
    PARTS,
    StaffEndpoint,
    placeholder_records,
)
from app.modules.employees.tests.factories import JOINED_ON
from app.modules.employees.tests.profiles import CONTACT, IBAN, NATIONAL_ID, ProfileRecords
from app.shared.models.audit import AuditEvent
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, ensure_test_user
from tests.support.api import endpoint_id, error_code, field_errors, send
from tests.support.http import module_client

CONTACT_DETAILS = f"{OWN_PROFILE}/contact-details"
OWN_CONTACTS = f"{OWN_PROFILE}/emergency-contacts"
each_endpoint = pytest.mark.parametrize("endpoint", OWN_ENDPOINTS, ids=endpoint_id)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    """With roles, which make a member of somebody who is no employee."""
    modules = ("users", "organizations", "employees", "access", "settings")
    async with module_client(settings, db_session, grants, *modules) as test_client:
        yield test_client


@pytest.fixture
async def me(db_session: AsyncSession, profile_a: ProfileRecords) -> Caller:
    """The colleague, of whom HR keeps one of everything, with no permission at all."""
    return await linked(db_session, profile_a.colleague_id, profile_a.organization_id)


async def _profile(client: httpx.AsyncClient, caller: Caller) -> dict[str, Any]:
    response = await client.get(OWN_PROFILE, headers=caller.headers)
    assert response.status_code == 200, response.text
    profile: dict[str, Any] = response.json()
    return profile


async def _give_role(session: AsyncSession, caller: Caller) -> None:
    """One that grants nothing, so the caller is a member of the organization and no more."""
    role = await RoleFactory().custom(session, caller.organization_id, {})
    await assign(session, caller.user_id, role.id, caller.organization_id)
    await session.commit()


class TestWhose:
    @each_endpoint
    async def test_requires_authentication_and_an_organization(
        self, client: httpx.AsyncClient, me: Caller, endpoint: StaffEndpoint
    ) -> None:
        records = placeholder_records()
        anonymous = {"X-Organization-ID": str(me.organization_id)}
        refused = await send(client, endpoint, anonymous, records)
        assert error_code(refused) == (401, "authentication_required")
        nowhere = {TEST_USER_HEADER: str(me.user_id)}
        refused = await send(client, endpoint, nowhere, records)
        assert error_code(refused) == (400, "organization_context_required")

    @each_endpoint
    async def test_ones_own_needs_no_permission(
        self,
        client: httpx.AsyncClient,
        me: Caller,
        profile_a: ProfileRecords,
        endpoint: StaffEndpoint,
    ) -> None:
        response = await send(client, endpoint, me.headers, profile_a)
        expected = {"POST": 201, "DELETE": 204}.get(endpoint.method, 200)
        assert response.status_code == expected, response.text

    @each_endpoint
    async def test_not_in_an_organization_one_is_no_member_of(
        self,
        client: httpx.AsyncClient,
        me: Caller,
        grants: GrantTable,
        profile_b: ProfileRecords,
        endpoint: StaffEndpoint,
    ) -> None:
        there = Caller(me.user_id, profile_b.organization_id)
        grants.grant(there.user_id, there.organization_id, *ALL_PERMISSIONS)
        response = await send(client, endpoint, there.headers, profile_b)
        assert error_code(response) == (403, "permission_denied")

    @each_endpoint
    async def test_a_member_who_is_no_employee_has_none(
        self,
        client: httpx.AsyncClient,
        db_session: AsyncSession,
        grants: GrantTable,
        profile_a: ProfileRecords,
        endpoint: StaffEndpoint,
    ) -> None:
        """Such as an administrator of the group, whatever they may do."""
        administrator = Caller(uuid.uuid7(), profile_a.organization_id)
        await ensure_test_user(db_session, administrator.user_id)
        await _give_role(db_session, administrator)
        grants.grant(administrator.user_id, administrator.organization_id, *ALL_PERMISSIONS)
        response = await send(client, endpoint, administrator.headers, profile_a)
        assert error_code(response) == (404, "not_found")

    @each_endpoint
    async def test_not_after_leaving(
        self,
        client: httpx.AsyncClient,
        db_session: AsyncSession,
        me: Caller,
        profile_a: ProfileRecords,
        endpoint: StaffEndpoint,
    ) -> None:
        await set_status(db_session, profile_a.colleague_id, "left", left_on=JOINED_ON)
        response = await send(client, endpoint, me.headers, profile_a)
        assert error_code(response) == (403, "permission_denied")
        # Whoever is still a member through a role is an employee no more.
        await _give_role(db_session, me)
        response = await send(client, endpoint, me.headers, profile_a)
        assert error_code(response) == (404, "not_found")


async def test_it_reaches_nobody_else(
    db_session: AsyncSession, me: Caller, profile_a: ProfileRecords
) -> None:
    """Even if a route passed on another employee's id."""
    own = OwnRecord(Principal(me.user_id), me.organization_id, profile_a.colleague_id)
    service = EmployeeService(db_session, own)
    assert (await service.get(profile_a.colleague_id)).id == profile_a.colleague_id
    for refused in (service.get, service.ensure_reached, service.lock):
        with pytest.raises(AppError, match="not_found"):
            await refused(profile_a.employee_id)


async def test_somebody_employed_in_two_organizations_has_one_in_each(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    me: Caller,
    profile_a: ProfileRecords,
    profile_b: ProfileRecords,
) -> None:
    await link_account(db_session, profile_b.employee_id, me.user_id)
    there = Caller(me.user_id, profile_b.organization_id)
    assert (await _profile(client, me))["employee"]["id"] == str(profile_a.colleague_id)
    assert (await _profile(client, there))["employee"]["id"] == str(profile_b.employee_id)


async def test_shows_everything_as_hr_sees_it(
    client: httpx.AsyncClient, me: Caller, hr: Caller, profile_a: ProfileRecords
) -> None:
    colleague = f"{EMPLOYEES}/{profile_a.colleague_id}"
    await client.patch(
        f"{colleague}/personal-details",
        headers=hr.headers,
        json={"version": 0, "national_id": NATIONAL_ID, "date_of_birth": "1990-02-03"},
    )

    async def as_hr(url: str) -> Any:
        return (await client.get(url, headers=hr.headers)).json()

    profile = await _profile(client, me)
    names = {
        "contract": "contracts",
        "contact": "emergency_contacts",
        "qualification": "qualifications",
        "certification": "certifications",
        "experience": "experiences",
        "employee_skill": "skills",
        "bank_account": "bank_accounts",
    }
    assert names.keys() == PARTS.keys()
    expected = {
        name: (await as_hr(PARTS[resource].format(parent=profile_a.colleague_id)))["items"]
        for resource, name in names.items()
    }
    assert all(len(items) == 1 for items in expected.values())
    expected["employee"] = await as_hr(colleague)
    expected["personal_details"] = await as_hr(f"{colleague}/personal-details")
    assert profile == expected


async def test_the_national_id_and_the_account_numbers_stay_covered(
    client: httpx.AsyncClient, me: Caller, hr: Caller, profile_a: ProfileRecords
) -> None:
    """Whoever picks up an unlocked phone can't copy them."""
    colleague = f"{EMPLOYEES}/{profile_a.colleague_id}"
    url = f"{colleague}/personal-details"
    body = {"version": 0, "national_id": NATIONAL_ID}
    await client.patch(url, headers=hr.headers, json=body)
    profile = await _profile(client, me)
    assert profile["personal_details"]["has_national_id"] is True
    assert profile["bank_accounts"][0]["number_ending"] == IBAN[-4:]
    for number in (NATIONAL_ID, IBAN):
        assert number not in json.dumps(profile)
    account = f"{PARTS['bank_account']}/{profile_a.bank_account_id}/number"
    for guarded in (f"{colleague}/national-id", account.format(parent=profile_a.colleague_id)):
        refused = await client.get(guarded, headers=me.headers)
        assert error_code(refused) == (403, "permission_denied")


async def test_one_of_whom_little_is_kept_reads_that(
    client: httpx.AsyncClient, db_session: AsyncSession, profile_a: ProfileRecords
) -> None:
    somebody = await linked(db_session, profile_a.employee_id, profile_a.organization_id)
    profile = await _profile(client, somebody)
    assert profile["employee"]["id"] == str(profile_a.employee_id)
    details = profile["personal_details"]
    assert (details["version"], details["has_national_id"]) == (0, False)
    lists = [value for value in profile.values() if isinstance(value, list)]
    assert lists == [[]] * 7


class TestContactDetails:
    async def test_they_change_how_to_reach_them(
        self, client: httpx.AsyncClient, me: Caller, db_session: AsyncSession
    ) -> None:
        body = {
            "version": 0,
            "personal_email": "synthetic.me@example.com",
            "personal_phone": "+20 100 000 0008",
            "home_address": "2 Synthetic Street",
        }
        recorded = await client.patch(CONTACT_DETAILS, headers=me.headers, json=body)
        assert recorded.status_code == 200, recorded.text
        details = recorded.json()
        assert {name: details[name] for name in body} == body | {"version": 1}
        assert (await _profile(client, me))["personal_details"] == details

        cleared = {"version": 1, "home_address": None}
        changed = await client.patch(CONTACT_DETAILS, headers=me.headers, json=cleared)
        assert (changed.json()["home_address"], changed.json()["version"]) == (None, 2)
        assert changed.json()["personal_phone"] == body["personal_phone"]
        stale = await client.patch(CONTACT_DETAILS, headers=me.headers, json=cleared)
        assert error_code(stale) == (409, "version_conflict")

        statement = select(AuditEvent).where(
            AuditEvent.entity_type == "employees.personal_details",
            AuditEvent.actor_user_id == me.user_id,
        )
        events = (await db_session.execute(statement)).scalars().all()
        assert len(events) == 2
        assert "Synthetic Street" not in json.dumps([e.changes for e in events], default=str)

    @pytest.mark.parametrize(
        "field", ["national_id", "date_of_birth", "gender", "marital_status", "nationality_code"]
    )
    async def test_the_rest_is_hrs_to_change(
        self, client: httpx.AsyncClient, me: Caller, field: str
    ) -> None:
        body = {"version": 0, field: None}
        refused = await client.patch(CONTACT_DETAILS, headers=me.headers, json=body)
        assert error_code(refused) == (422, "validation_error")
        assert field_errors(refused) == {(field, "unknown_field")}


class TestEmergencyContacts:
    async def test_they_keep_their_own(
        self, client: httpx.AsyncClient, me: Caller, profile_a: ProfileRecords
    ) -> None:
        added = await client.post(OWN_CONTACTS, headers=me.headers, json=CONTACT)
        assert added.json()["employee_id"] == str(profile_a.colleague_id)
        url = f"{OWN_CONTACTS}/{profile_a.contact_id}"
        assert (await client.delete(url, headers=me.headers)).status_code == 204
        assert (await _profile(client, me))["emergency_contacts"] == [added.json()]

    async def test_up_to_five(self, client: httpx.AsyncClient, me: Caller) -> None:
        for _ in range(4):
            added = await client.post(OWN_CONTACTS, headers=me.headers, json=CONTACT)
            assert added.status_code == 201, added.text
        refused = await client.post(OWN_CONTACTS, headers=me.headers, json=CONTACT)
        assert error_code(refused) == (409, "employees.list_full")

    async def test_never_anybody_elses(
        self, client: httpx.AsyncClient, db_session: AsyncSession, profile_a: ProfileRecords
    ) -> None:
        somebody = await linked(db_session, profile_a.employee_id, profile_a.organization_id)
        url = f"{OWN_CONTACTS}/{profile_a.contact_id}"
        body = {"version": 1, "name": "Synthetic"}
        for refused in (
            await client.patch(url, headers=somebody.headers, json=body),
            await client.delete(url, headers=somebody.headers),
        ):
            assert error_code(refused) == (404, "not_found")
        kept = await db_session.get(EmergencyContact, profile_a.contact_id)
        assert kept is not None
        assert kept.version == 1
