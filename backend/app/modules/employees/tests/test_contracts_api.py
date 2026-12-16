"""Employment contracts (D-100): their terms, that they never overlap, and that none outlasts the
employment. The fixture's contract runs from 2026-01-04 without an end."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.permissions import CONTRACTS_VIEW
from app.modules.employees.tests.api import act
from app.modules.employees.tests.endpoints import CONTACTS, CONTRACTS, EMPLOYEES, TYPES
from app.modules.employees.tests.profiles import ProfileFactories, ProfileRecords, terms
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

OVERLAP = (409, "employees.contract_overlap")


class Contracts:
    """The colleague's contracts, through the API."""

    def __init__(self, client: httpx.AsyncClient, caller: Caller, records: ProfileRecords) -> None:
        self.client = client
        self.headers = caller.headers
        self.records = records
        self.url = CONTRACTS.format(parent=records.colleague_id)

    async def all(self) -> list[dict[str, Any]]:
        response = await self.client.get(self.url, headers=self.headers)
        assert response.status_code == 200, response.text
        items: list[dict[str, Any]] = response.json()["items"]
        return items

    async def add(self, **changes: Any) -> httpx.Response:
        body = terms(self.records, **changes)
        return await self.client.post(self.url, headers=self.headers, json=body)

    async def edit(
        self, contract_id: object | None = None, *, version: int = 1, **changes: Any
    ) -> httpx.Response:
        """The fixture's contract, unless another one is named."""
        url = f"{self.url}/{contract_id or self.records.contract_id}"
        body = changes | {"version": version}
        return await self.client.patch(url, headers=self.headers, json=body)


@pytest.fixture
def contracts(client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords) -> Contracts:
    return Contracts(client, hr, profile_a)


async def test_adds_one_and_reads_it_back(
    contracts: Contracts, db_session: AsyncSession, profile_a: ProfileRecords
) -> None:
    body = {"starts_on": "2025-01-01", "ends_on": "2025-12-31", "probation_ends_on": "2025-03-31"}
    added = await contracts.add(**body)
    assert added.status_code == 201, added.text
    contract = added.json()
    assert {name: contract[name] for name in body} == body
    assert (contract["reference"], contract["notice_days"]) == ("SYN-C-NEW", 30)
    assert contract["employment_type"]["id"] == str(profile_a.employment_type_id)
    assert (contract["ended_on"], contract["version"]) == (None, 1)
    assert added.headers["Location"] == f"{contracts.url}/{contract['id']}"

    read = await contracts.client.get(added.headers["Location"], headers=contracts.headers)
    assert read.json() == contract
    latest_first = [item["id"] for item in await contracts.all()]
    assert latest_first == [str(profile_a.contract_id), contract["id"]]
    actions = await audited_actions(db_session, "employees.contract", uuid.UUID(contract["id"]))
    assert actions == ["employees.contract.created"]


@pytest.mark.parametrize(
    ("dates", "allowed"),
    [
        ({"starts_on": "2025-01-01", "ends_on": "2026-01-03"}, True),
        ({"starts_on": "2025-01-01", "ends_on": "2026-01-04"}, False),
        ({"starts_on": "2025-01-01"}, False),
        ({"starts_on": "2025-01-01", "ends_on": "2026-06-30", "ended_on": "2026-01-03"}, True),
        ({"starts_on": "2026-01-04"}, False),
        ({"starts_on": "2030-01-01"}, False),
    ],
)
async def test_one_never_overlaps_an_open_ended_one(
    contracts: Contracts, dates: dict[str, str], *, allowed: bool
) -> None:
    added = await contracts.add(**dates)
    if allowed:
        assert added.status_code == 201, added.text
    else:
        assert error_code(added) == OVERLAP
        assert len(await contracts.all()) == 1


async def test_new_terms_follow_the_day_the_old_ones_ended(contracts: Contracts) -> None:
    """Ending the one in force makes room from the next day on, and reopening it takes it back."""
    assert (await contracts.edit(ended_on="2026-06-30")).status_code == 200
    assert error_code(await contracts.add(starts_on="2026-06-30")) == OVERLAP
    following = await contracts.add(starts_on="2026-07-01", ends_on="2026-12-31")
    assert following.status_code == 201, following.text

    assert error_code(await contracts.edit(version=2, ended_on=None)) == OVERLAP
    longer = await contracts.edit(version=2, ended_on="2026-07-01")
    assert error_code(longer) == OVERLAP
    assert error_code(await contracts.edit(following.json()["id"], starts_on="2026-06-30")) == (
        OVERLAP
    )
    moved = await contracts.edit(following.json()["id"], starts_on="2026-08-01")
    assert moved.json()["starts_on"] == "2026-08-01"


async def test_an_employees_contracts_have_nothing_to_do_with_anothers(
    contracts: Contracts, client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
) -> None:
    contracts.url = CONTRACTS.format(parent=profile_a.employee_id)
    added = await contracts.add()
    assert added.status_code == 201, added.text
    await act(client, hr, profile_a.colleague_id, "end-employment", left_on="2026-06-30")
    assert await contracts.all() == [added.json()]


@pytest.mark.parametrize(
    ("dates", "wrong"),
    [
        ({"ends_on": "2024-12-31"}, {"ends_on"}),
        ({"ended_on": "2024-12-31"}, {"ended_on"}),
        ({"ended_on": "2026-01-01"}, {"ended_on"}),
        ({"probation_ends_on": "2024-12-31"}, {"probation_ends_on"}),
        ({"probation_ends_on": "2026-01-01"}, {"probation_ends_on"}),
        ({"ended_on": "2024-01-01", "probation_ends_on": "2024-01-01"}, None),
    ],
)
async def test_every_day_is_within_the_agreed_ones(
    contracts: Contracts, dates: dict[str, str], wrong: set[str] | None
) -> None:
    """Every wrong one is named in one answer."""
    refused = await contracts.add(**{"starts_on": "2025-01-01", "ends_on": "2025-12-31"} | dates)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {(field, "out_of_range") for field in wrong or dates}


@pytest.mark.parametrize("days", [-1, 366])
async def test_a_notice_is_at_most_a_year(contracts: Contracts, days: int) -> None:
    refused = await contracts.edit(notice_days=days)
    assert field_errors(refused) == {("notice_days", "out_of_range")}


async def test_a_one_day_contract_is_possible(contracts: Contracts) -> None:
    day = "2025-12-31"
    added = await contracts.add(starts_on=day, ends_on=day, probation_ends_on=day, ended_on=day)
    assert added.status_code == 201, added.text


async def test_the_type_is_one_of_the_organizations_and_active(
    contracts: Contracts, profile_a: ProfileRecords, profile_b: ProfileRecords
) -> None:
    dates = {"starts_on": "2025-01-01", "ends_on": "2025-12-31"}
    for unknown in (uuid.uuid7(), profile_b.employment_type_id):
        refused = await contracts.add(employment_type_id=unknown, **dates)
        assert field_errors(refused) == {("employment_type_id", "invalid_reference")}

    url = f"{TYPES}/{profile_a.employment_type_id}/actions/deactivate"
    await contracts.client.post(url, headers=contracts.headers, json={"version": 1})
    refused = await contracts.add(**dates)
    assert field_errors(refused) == {("employment_type_id", "inactive_reference")}
    kept = await contracts.edit(
        employment_type_id=str(profile_a.employment_type_id), ends_on="2026-12-31"
    )
    assert kept.status_code == 200, kept.text


async def test_a_type_can_require_the_day_it_ends(
    contracts: Contracts, factories: ProfileFactories, db_session: AsyncSession
) -> None:
    organization_id = contracts.records.organization_id
    fixed = await factories.types.create(
        db_session, organization_id=organization_id, requires_end_date=True
    )
    type_id, code = str(fixed.id), fixed.code
    await db_session.commit()
    required = {("ends_on", "required")}
    assert field_errors(await contracts.edit(employment_type_id=type_id)) == required
    changed = await contracts.edit(employment_type_id=type_id, ends_on="2026-12-31")
    assert changed.json()["employment_type"]["code"] == code
    assert field_errors(await contracts.edit(version=2, ends_on=None)) == required
    unrelated = await contracts.edit(version=2, notice_days=15)
    assert unrelated.json()["notice_days"] == 15


async def test_the_employee_the_type_and_the_start_cant_be_cleared(contracts: Contracts) -> None:
    refused = await contracts.edit(starts_on=None, employment_type_id=None)
    assert field_errors(refused) == {
        ("starts_on", "required"),
        ("employment_type_id", "required"),
    }
    moved = await contracts.edit(employee_id=str(contracts.records.employee_id))
    assert field_errors(moved) == {("employee_id", "unknown_field")}


async def test_changes_need_the_current_version(contracts: Contracts) -> None:
    assert error_code(await contracts.edit(version=7, notice_days=1)) == (409, "version_conflict")


class TestTheEndOfTheEmployment:
    async def test_it_ends_the_contract_in_force(
        self, contracts: Contracts, client: httpx.AsyncClient, hr: Caller
    ) -> None:
        """The day it was agreed to end is kept beside the day it did."""
        await contracts.edit(ends_on="2026-12-31")
        colleague = contracts.records.colleague_id
        await act(client, hr, colleague, "end-employment", left_on="2026-06-30")
        (contract,) = await contracts.all()
        assert (contract["ends_on"], contract["ended_on"]) == ("2026-12-31", "2026-06-30")

    async def test_it_may_end_on_a_contracts_first_day(
        self, contracts: Contracts, client: httpx.AsyncClient, hr: Caller
    ) -> None:
        await contracts.edit(ended_on="2026-06-29")
        await contracts.add(starts_on="2026-06-30")
        colleague = contracts.records.colleague_id
        ended = await act(client, hr, colleague, "end-employment", left_on="2026-06-30")
        assert ended.status_code == 200, ended.text
        days = [(contract["starts_on"], contract["ended_on"]) for contract in await contracts.all()]
        assert days == [("2026-06-30", "2026-06-30"), ("2026-01-04", "2026-06-29")]

    async def test_one_that_was_over_stays_as_it_was(
        self, contracts: Contracts, client: httpx.AsyncClient, hr: Caller
    ) -> None:
        await contracts.edit(ends_on="2026-06-30")
        colleague = contracts.records.colleague_id
        await act(client, hr, colleague, "end-employment", left_on="2026-06-30")
        (contract,) = await contracts.all()
        assert (contract["ended_on"], contract["version"]) == (None, 2)

    async def test_a_later_contract_is_in_the_way(
        self, contracts: Contracts, client: httpx.AsyncClient, hr: Caller
    ) -> None:
        await contracts.edit(ended_on="2026-06-30")
        later = (await contracts.add(starts_on="2026-08-01")).json()
        colleague = contracts.records.colleague_id
        blocked = await act(client, hr, colleague, "end-employment", left_on="2026-07-31")
        assert error_code(blocked) == (409, "employees.has_later_contract")

        await client.delete(f"{contracts.url}/{later['id']}", headers=hr.headers)
        ended = await act(client, hr, colleague, "end-employment", left_on="2026-07-31")
        assert ended.status_code == 200, ended.text

    async def test_no_contract_outlasts_it(
        self, contracts: Contracts, client: httpx.AsyncClient, hr: Caller
    ) -> None:
        """Corrections stay possible, up to the last day. Someone who comes back gets a new one."""
        colleague = contracts.records.colleague_id
        await act(client, hr, colleague, "end-employment", left_on="2026-06-30")
        outlasting = (409, "employees.contract_outlasts_employment")
        assert error_code(await contracts.edit(version=2, ended_on="2026-07-01")) == outlasting
        assert error_code(await contracts.edit(version=2, ended_on=None)) == outlasting
        corrected = await contracts.edit(version=2, ended_on="2026-06-15")
        assert corrected.status_code == 200, corrected.text
        restored = await contracts.edit(version=3, ended_on="2026-06-30")
        assert restored.status_code == 200, restored.text
        assert error_code(await contracts.add(starts_on="2026-07-01")) == outlasting

        await act(client, hr, colleague, "reinstate")
        assert (await contracts.add(starts_on="2026-09-01")).status_code == 201


async def test_one_entered_by_mistake_is_deleted(
    contracts: Contracts, db_session: AsyncSession, profile_a: ProfileRecords
) -> None:
    """Until then, the employee's record can't be."""
    employee = f"{EMPLOYEES}/{profile_a.colleague_id}"
    in_use = await contracts.client.delete(employee, headers=contracts.headers)
    assert error_code(in_use) == (409, "record_in_use")
    contacts = CONTACTS.format(parent=profile_a.colleague_id)
    kept = await contracts.client.get(contacts, headers=contracts.headers)
    assert [item["id"] for item in kept.json()["items"]] == [str(profile_a.contact_id)]

    url = f"{contracts.url}/{profile_a.contract_id}"
    assert (await contracts.client.delete(url, headers=contracts.headers)).status_code == 204
    assert await contracts.all() == []
    actions = await audited_actions(db_session, "employees.contract", profile_a.contract_id)
    assert actions[-1] == "employees.contract.deleted"
    deleted = await contracts.client.delete(employee, headers=contracts.headers)
    assert deleted.status_code == 204


async def test_a_narrow_grant_shows_the_contracts_of_the_employees_it_reaches(
    client: httpx.AsyncClient, grants: GrantTable, profile_a: ProfileRecords
) -> None:
    caller = Caller(uuid.uuid7(), profile_a.organization_id)
    for reached, status in ((profile_a.colleague_id, 200), (profile_a.employee_id, 404)):
        reach = Reach(employee_ids=frozenset({reached}))
        grants.grant(
            caller.user_id,
            caller.organization_id,
            CONTRACTS_VIEW,
            scope=DataScope.TEAM,
            reach=reach,
        )
        url = CONTRACTS.format(parent=profile_a.colleague_id)
        assert (await client.get(url, headers=caller.headers)).status_code == status
