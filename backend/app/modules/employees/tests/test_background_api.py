"""Qualifications, certificates, experience, and skills (D-101): what is kept of each, and by which
rules. The employee here starts with none; the fixture's colleague has one of each."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.services.background import (
    CertificationService,
    EmployeeSkillService,
    ExperienceService,
    QualificationService,
)
from app.modules.employees.tests.endpoints import EMPLOYEES, PARTS, SKILLS
from app.modules.employees.tests.profiles import (
    BANK_ACCOUNT,
    CERTIFICATION,
    CONTACT,
    EXPERIENCE,
    QUALIFICATION,
    ProfileRecords,
)
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

SERVICES = {
    "qualification": QualificationService,
    "certification": CertificationService,
    "experience": ExperienceService,
    "employee_skill": EmployeeSkillService,
}
BODIES = {
    "qualification": QUALIFICATION,
    "certification": CERTIFICATION,
    "experience": EXPERIENCE,
}


class Parts:
    """What belongs to the employee, who starts with nothing, through the API."""

    def __init__(self, client: httpx.AsyncClient, caller: Caller, employee_id: uuid.UUID) -> None:
        self.client = client
        self.headers = caller.headers
        self.employee_id = employee_id

    def url(self, kind: str, record_id: object | None = None) -> str:
        path = PARTS[kind].format(parent=self.employee_id)
        return path if record_id is None else f"{path}/{record_id}"

    async def all(self, kind: str) -> list[dict[str, Any]]:
        response = await self.client.get(self.url(kind), headers=self.headers)
        assert response.status_code == 200, response.text
        items: list[dict[str, Any]] = response.json()["items"]
        return items

    async def add(self, kind: str, **values: Any) -> httpx.Response:
        body = BODIES.get(kind, {}) | values
        return await self.client.post(self.url(kind), headers=self.headers, json=body)

    async def added(self, kind: str, **values: Any) -> dict[str, Any]:
        response = await self.add(kind, **values)
        assert response.status_code == 201, response.text
        record: dict[str, Any] = response.json()
        return record

    async def edit(self, kind: str, record: dict[str, Any], **changes: Any) -> httpx.Response:
        body = {"version": record["version"], **changes}
        url = self.url(kind, record["id"])
        return await self.client.patch(url, headers=self.headers, json=body)


@pytest.fixture
def parts(client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords) -> Parts:
    return Parts(client, hr, profile_a.employee_id)


@pytest.mark.parametrize("kind", BODIES)
async def test_adds_one_reads_it_back_changes_it_and_removes_it(
    parts: Parts, db_session: AsyncSession, kind: str
) -> None:
    record = await parts.added(kind)
    body = BODIES[kind]
    assert {name: record[name] for name in body} == body
    assert (record["employee_id"], record["version"]) == (str(parts.employee_id), 1)
    assert await parts.all(kind) == [record]

    field = {"qualification": "title", "certification": "name", "experience": "employer"}[kind]
    changed = await parts.edit(kind, record, **{field: "  Synthetic Changed "})
    assert changed.status_code == 200, changed.text
    expected = record | {field: "Synthetic Changed", "version": 2}
    assert changed.json() | {"updated_at": record["updated_at"]} == expected
    assert error_code(await parts.edit(kind, record)) == (409, "version_conflict")

    gone = await parts.client.delete(parts.url(kind, record["id"]), headers=parts.headers)
    assert gone.status_code == 204
    assert await parts.all(kind) == []
    actions = await audited_actions(db_session, f"employees.{kind}", uuid.UUID(record["id"]))
    assert actions == [f"employees.{kind}.{verb}" for verb in ("created", "updated", "deleted")]


@pytest.mark.parametrize(
    ("kind", "minimum", "nulls"),
    [
        ("qualification", {"level": "other", "title": "Synthetic"}, {"institution"}),
        ("certification", {"name": "Synthetic"}, {"issuer", "issued_on", "expires_on"}),
        (
            "experience",
            {"employer": "Synthetic", "job_title": "Synthetic", "starts_on": "2020-01-01"},
            {"ends_on", "summary"},
        ),
    ],
)
async def test_the_rest_is_optional_and_null_clears_it(
    parts: Parts, kind: str, minimum: dict[str, Any], nulls: set[str]
) -> None:
    response = await parts.client.post(parts.url(kind), headers=parts.headers, json=minimum)
    assert response.status_code == 201, response.text
    assert {response.json()[name] for name in nulls} == {None}

    full = await parts.added(kind)
    cleared = await parts.edit(kind, full, **dict.fromkeys(nulls))
    assert {cleared.json()[name] for name in nulls} == {None}
    kept = await parts.edit(kind, cleared.json(), **dict.fromkeys(minimum))
    assert field_errors(kept) == {(name, "required") for name in minimum}


@pytest.mark.parametrize(
    ("kind", "values", "field", "code"),
    [
        ("qualification", {"level": "guru"}, "level", "invalid_choice"),
        ("qualification", {"completed_year": 1949}, "completed_year", "out_of_range"),
        ("certification", {"remind_days_before": 366}, "remind_days_before", "out_of_range"),
        ("certification", {"remind_days_before": -1}, "remind_days_before", "out_of_range"),
        ("certification", {"expires_on": "2025-02-28"}, "expires_on", "out_of_range"),
        ("experience", {"ends_on": "2016-04-30"}, "ends_on", "out_of_range"),
        ("experience", {"summary": "x" * 1001}, "summary", "too_long"),
        ("experience", {"employer": "  "}, "employer", "too_short"),
    ],
)
async def test_refuses_what_cant_be_right(
    parts: Parts, kind: str, values: dict[str, Any], field: str, code: str
) -> None:
    refused = await parts.add(kind, **values)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {(field, code)}
    record = await parts.added(kind)
    changed = await parts.edit(kind, record, **values)
    assert field_errors(changed) == {(field, code)}


@pytest.mark.parametrize(
    ("kind", "first", "last"),
    [("certification", "issued_on", "expires_on"), ("experience", "starts_on", "ends_on")],
)
async def test_the_first_day_alone_cant_pass_the_last(
    parts: Parts, kind: str, first: str, last: str
) -> None:
    record = await parts.added(kind)
    moved = await parts.edit(kind, record, **{first: "2030-01-01"})
    assert field_errors(moved) == {(last, "out_of_range")}
    one_day = await parts.edit(kind, record, **{first: record[last]})
    assert one_day.status_code == 200, one_day.text


@pytest.mark.parametrize(
    ("kind", "field", "values", "ordered"),
    [
        ("qualification", "completed_year", [2010, None, 2020], [None, 2020, 2010]),
        (
            "certification",
            "expires_on",
            [None, "2030-01-01", "2029-01-01"],
            ["2029-01-01", "2030-01-01", None],
        ),
        (
            "experience",
            "starts_on",
            ["2012-01-01", "2016-01-01", "2014-01-01"],
            ["2016-01-01", "2014-01-01", "2012-01-01"],
        ),
    ],
)
async def test_the_one_that_matters_now_comes_first(
    parts: Parts, kind: str, field: str, values: list[Any], ordered: list[Any]
) -> None:
    for value in values:
        await parts.added(kind, **{field: value})
    assert [record[field] for record in await parts.all(kind)] == ordered


@pytest.mark.parametrize("kind", BODIES)
async def test_a_full_list_takes_no_more(
    parts: Parts, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    monkeypatch.setattr(SERVICES[kind], "limit", 2)
    records = [await parts.added(kind) for _ in range(2)]
    assert error_code(await parts.add(kind)) == (409, "employees.list_full")
    await parts.client.delete(parts.url(kind, records[0]["id"]), headers=parts.headers)
    assert (await parts.add(kind)).status_code == 201


class TestSkills:
    async def test_an_employee_gets_one_of_the_list_and_a_level(
        self, parts: Parts, profile_a: ProfileRecords
    ) -> None:
        record = await parts.added("employee_skill", skill_id=str(profile_a.skill_id))
        assert record["level"] is None
        skill = record["skill"]
        assert (skill["id"], skill["kind"]) == (str(profile_a.skill_id), "specialization")
        rated = await parts.edit("employee_skill", record, level="expert")
        assert (rated.json()["level"], rated.json()["skill"]) == ("expert", skill)
        cleared = await parts.edit("employee_skill", rated.json(), level=None)
        assert cleared.json()["level"] is None

    async def test_each_skill_once(self, parts: Parts, profile_a: ProfileRecords) -> None:
        await parts.added("employee_skill", skill_id=str(profile_a.skill_id))
        again = await parts.add("employee_skill", skill_id=str(profile_a.skill_id))
        assert error_code(again) == (409, "duplicate_record")
        assert field_errors(again) == {("skill_id", "not_unique")}

    async def test_it_comes_from_the_organizations_list(
        self, parts: Parts, profile_b: ProfileRecords
    ) -> None:
        for foreign in (profile_b.skill_id, uuid.uuid7()):
            refused = await parts.add("employee_skill", skill_id=str(foreign))
            assert error_code(refused) == (422, "validation_error")
            assert field_errors(refused) == {("skill_id", "invalid_reference")}

    async def test_an_inactive_one_stays_with_whoever_has_it(
        self, parts: Parts, hr: Caller, profile_a: ProfileRecords
    ) -> None:
        url = f"{SKILLS}/{profile_a.skill_id}/actions/deactivate"
        await parts.client.post(url, headers=hr.headers, json={"version": 1})
        refused = await parts.add("employee_skill", skill_id=str(profile_a.skill_id))
        assert field_errors(refused) == {("skill_id", "inactive_reference")}

        colleague = Parts(parts.client, hr, profile_a.colleague_id)
        [record] = await colleague.all("employee_skill")
        rated = await colleague.edit("employee_skill", record, level="advanced")
        assert rated.json()["level"] == "advanced"

    async def test_another_skill_is_another_entry(
        self, parts: Parts, profile_a: ProfileRecords
    ) -> None:
        record = await parts.added("employee_skill", skill_id=str(profile_a.skill_id))
        refused = await parts.edit("employee_skill", record, skill_id=str(profile_a.skill_id))
        assert field_errors(refused) == {("skill_id", "unknown_field")}


class TestTheList:
    """`CatalogService` is covered by `test_employment_types_api.py`: here is what differs."""

    async def test_specializations_and_skills_are_told_apart(
        self, client: httpx.AsyncClient, hr: Caller
    ) -> None:
        for code, kind in (("scada", "specialization"), ("plc", "skill")):
            body = {"code": code, "kind": kind, "name_en": f"Synthetic {code}"}
            added = await client.post(SKILLS, headers=hr.headers, json=body)
            assert added.status_code == 201, added.text
            assert added.headers["Location"] == f"{SKILLS}/{added.json()['id']}"
        listed = await client.get(SKILLS, headers=hr.headers, params={"kind": "skill"})
        assert [item["code"] for item in listed.json()["items"]] == ["PLC"]
        found = await client.get(SKILLS, headers=hr.headers, params={"q": "scada"})
        assert [item["code"] for item in found.json()["items"]] == ["SCADA"]

    async def test_codes_are_unique_and_the_kind_is_required(
        self, client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
    ) -> None:
        skill = await client.get(f"{SKILLS}/{profile_a.skill_id}", headers=hr.headers)
        body = {"code": skill.json()["code"].lower(), "kind": "skill", "name_en": "Synthetic"}
        again = await client.post(SKILLS, headers=hr.headers, json=body)
        assert field_errors(again) == {("code", "not_unique")}
        del body["kind"]
        missing = await client.post(SKILLS, headers=hr.headers, json=body)
        assert field_errors(missing) == {("kind", "required")}

    async def test_one_somebody_has_is_not_deleted(
        self, client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
    ) -> None:
        refused = await client.delete(f"{SKILLS}/{profile_a.skill_id}", headers=hr.headers)
        assert error_code(refused) == (409, "record_in_use")


async def test_they_go_with_a_record_entered_by_mistake(
    parts: Parts, profile_a: ProfileRecords
) -> None:
    """With all that HR recorded of them, whatever its kind. Only a contract is in the way."""
    new = {
        **BODIES,
        "employee_skill": {"skill_id": str(profile_a.skill_id)},
        "contact": CONTACT,
        "bank_account": BANK_ACCOUNT,
    }
    assert new.keys() == PARTS.keys() - {"contract"}
    for kind, body in new.items():
        await parts.added(kind, **body)
    url = f"{EMPLOYEES}/{parts.employee_id}"
    details = {"version": 0, "gender": "female"}
    recorded = await parts.client.patch(
        f"{url}/personal-details", headers=parts.headers, json=details
    )
    assert recorded.status_code == 200, recorded.text
    assert (await parts.client.delete(url, headers=parts.headers)).status_code == 204
