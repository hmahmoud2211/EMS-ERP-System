"""Importing employees from a file (Q-013, D-112): the check, the import, and what each refuses."""

import uuid
from datetime import date
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.employees.events import EMPLOYEE_ONBOARDED
from app.modules.employees.models import Employee, EmploymentContract
from app.modules.employees.permissions import CONTRACTS_MANAGE, CREATE
from app.modules.employees.services.imports.service import MAX_ISSUES
from app.modules.employees.services.imports.sheet import MAX_BYTES
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.imports import (
    CHECK,
    IMPORTS,
    Cells,
    Importer,
    Problem,
    as_csv,
    employment_type_code,
    placement_codes,
    problems_in,
)
from app.modules.employees.tests.profiles import ProfileFactories, ProfileRecords
from app.modules.organizations.interface import Department
from app.shared.models.audit import AuditEvent
from app.shared.models.files import FileStatus, StoredFile
from app.shared.models.outbox import OutboxEvent
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.api import error_code, field_errors

BOTH = pytest.mark.parametrize("url", [CHECK, IMPORTS], ids=["check", "import"])


@pytest.fixture
async def importer(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    storage: ObjectStorage,
    hr: Caller,
    profile_a: ProfileRecords,
) -> Importer:
    codes = await placement_codes(db_session, profile_a)
    employment_type = await employment_type_code(db_session, profile_a)
    return Importer(client, db_session, storage, hr, codes, employment_type)


def _arabic(digits: str) -> str:
    """Typed on an Arabic keyboard."""
    return "".join(chr(0x660 + int(each)) if each.isdigit() else each for each in digits)


async def _imported(session: AsyncSession) -> dict[str, Employee]:
    """Everyone whose code an import here gives."""
    statement = select(Employee).where(Employee.employee_code.like("SYN-I%"))
    return {each.employee_code: each for each in (await session.execute(statement)).scalars()}


async def test_adds_everyone_in_the_file(
    importer: Importer, db_session: AsyncSession, profile_a: ProfileRecords, hr: Caller
) -> None:
    """A manager may come after whoever reports to them, and codes may be in lower case."""
    engineer = importer.person(1, manager="syn-i002", employment_type=importer.employment_type)
    engineer |= {"full_name_ar": "مهندس تجريبي", "work_phone": _arabic("+20 100 000 0001")}
    lead = importer.person(2, employee_code="syn-i002", is_team_lead="Yes", notice_days="60")
    lead |= {"employment_type": importer.employment_type.lower(), "contract_reference": "SYN-C7"}
    lead |= {"contract_starts_on": "2024-06-01", "contract_ends_on": "2027/5/31"}
    plain = importer.person(3, team=None, job_position=None, manager=None, is_team_lead="لا")
    plain["full_name_ar"] = plain.pop("full_name_en")
    file_id = await importer.upload(engineer, lead, plain)

    response = await importer.send(IMPORTS, file_id)
    assert response.status_code == 201, response.text
    assert response.json() == {"employees": 3, "contracts": 2}

    added = await _imported(db_session)
    first, second, third = (added[f"SYN-I00{number}"] for number in (1, 2, 3))
    assert {each.organization_id for each in added.values()} == {profile_a.organization_id}
    assert (first.manager_employee_id, second.manager_employee_id) == (
        second.id,
        profile_a.employee_id,
    )
    assert (first.full_name_ar, first.work_phone) == ("مهندس تجريبي", "+20 100 000 0001")
    assert (first.branch_id, first.department_id) == (profile_a.branch_id, profile_a.department_id)
    assert (first.team_id, first.job_position_id) == (profile_a.team_id, profile_a.position_id)
    assert (first.is_team_lead, second.is_team_lead, third.is_team_lead) == (False, True, False)
    assert (third.team_id, third.manager_employee_id, third.joined_on) == (
        None,
        None,
        date(2024, 5, 1),
    )
    contracts = {
        each.employee_id: (each.starts_on, each.ends_on, each.notice_days, each.reference)
        for each in (await db_session.execute(select(EmploymentContract))).scalars()
    }
    assert contracts[first.id] == (date(2024, 5, 1), None, None, None)
    assert contracts[second.id] == (date(2024, 6, 1), date(2027, 5, 31), 60, "SYN-C7")
    assert third.id not in contracts

    # As if HR had entered each of them, who are no new hires.
    created = select(AuditEvent.entity_id).where(AuditEvent.actor_user_id == hr.user_id)
    audited = set((await db_session.execute(created)).scalars())
    assert audited >= {each.id for each in added.values()}
    onboarded = select(func.count()).where(OutboxEvent.event_type == EMPLOYEE_ONBOARDED.name)
    assert await db_session.scalar(onboarded) == 0


async def test_the_check_writes_nothing(importer: Importer, db_session: AsyncSession) -> None:
    file_id = await importer.upload(
        importer.person(1, employment_type=importer.employment_type), importer.person(2)
    )
    before = await db_session.scalar(select(func.count()).select_from(AuditEvent))
    answer = await importer.check_file(file_id)
    assert answer == {"employees": 2, "contracts": 1, "issue_count": 0, "issues": []}
    assert await _imported(db_session) == {}
    assert await db_session.scalar(select(func.count()).select_from(AuditEvent)) == before

    assert (await importer.send(IMPORTS, file_id)).status_code == 201
    assert len(await _imported(db_session)) == 2


async def test_the_file_goes_with_the_import(importer: Importer, db_session: AsyncSession) -> None:
    """It has names and phone numbers, and nothing needs it any more."""
    file_id = await importer.upload(importer.person())
    key = {"Idempotency-Key": str(uuid.uuid7())}
    first = await importer.send(IMPORTS, file_id, headers=key)
    file = await db_session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
    assert file.status == FileStatus.RELEASED

    # The same request once more, such as after a lost answer, isn't a second import.
    again = await importer.send(IMPORTS, file_id, headers=key)
    assert (first.status_code, again.status_code, again.json()) == (201, 201, first.json())
    other = await importer.send(IMPORTS, file_id)
    assert field_errors(other) == {("file_id", "invalid_reference")}


async def test_one_problem_stops_the_whole_import(
    importer: Importer, db_session: AsyncSession
) -> None:
    file_id = await importer.upload(importer.person(1), importer.person(2, department="NOWHERE"))
    refused = await importer.send(IMPORTS, file_id)
    assert error_code(refused) == (409, "employees.import_has_problems")
    assert await _imported(db_session) == {}
    # The file is still there, to be checked again.
    assert problems_in(await importer.check_file(file_id)) == [
        (3, "department", "employees.import.unknown_code")
    ]


CELLS: list[tuple[Cells, str, str]] = [
    ({"employee_code": "no spaces"}, "employee_code", "invalid_format"),
    ({"full_name_en": "x" * 201}, "full_name_en", "too_long"),
    ({"work_email": "nobody"}, "work_email", "invalid_format"),
    ({"work_phone": "2.01E+11"}, "work_phone", "invalid_format"),
    ({"branch": "NOWHERE"}, "branch", "employees.import.unknown_code"),
    ({"team": "NOWHERE"}, "team", "employees.import.unknown_code"),
    ({"job_position": "NOWHERE"}, "job_position", "employees.import.unknown_code"),
    ({"manager": "NOBODY"}, "manager", "employees.import.unknown_code"),
    ({"joined_on": "3/4/2024"}, "joined_on", "employees.import.not_a_date"),
    ({"joined_on": "2024-02-30"}, "joined_on", "employees.import.not_a_date"),
    ({"joined_on": "45413"}, "joined_on", "employees.import.not_a_date"),
    ({"is_team_lead": "maybe"}, "is_team_lead", "employees.import.not_yes_or_no"),
    ({"employment_type": "NOTHING"}, "employment_type", "employees.import.unknown_code"),
    ({"contract_reference": "SYN-C1"}, "employment_type", "required"),
]


@pytest.mark.parametrize(("cells", "column", "code"), CELLS)
async def test_names_the_cell_with_a_problem(
    importer: Importer, cells: Cells, column: str, code: str
) -> None:
    rows = importer.person(1), importer.person(2) | cells
    assert await importer.problems(*rows) == [(3, column, code)]


@pytest.mark.parametrize(
    ("cells", "column", "code"),
    [
        ({"notice_days": "a month"}, "notice_days", "employees.import.not_a_number"),
        ({"notice_days": "9999"}, "notice_days", "out_of_range"),
        ({"notice_days": "9" * 5000}, "notice_days", "employees.import.not_a_number"),
        ({"contract_ends_on": "2024-04-30"}, "contract_ends_on", "out_of_range"),
        ({"probation_ends_on": "2024-04-30"}, "probation_ends_on", "out_of_range"),
        ({"contract_reference": "x" * 51}, "contract_reference", "too_long"),
    ],
)
async def test_names_the_cell_of_a_contract(
    importer: Importer, cells: Cells, column: str, code: str
) -> None:
    row = importer.person(1, employment_type=importer.employment_type) | cells
    assert await importer.problems(row) == [(2, column, code)]


async def test_finds_every_unreadable_cell_of_a_row_at_once(importer: Importer) -> None:
    row = importer.person(1, full_name_en=None, branch="NOWHERE", joined_on=None, work_email="no")
    row |= {"employment_type": "NOTHING", "contract_ends_on": "soon"}
    found = await importer.problems(row, importer.person(2))
    assert set(found) == {
        (2, "full_name_en", "employees.import.no_name"),
        (2, "branch", "employees.import.unknown_code"),
        (2, "joined_on", "required"),
        (2, "work_email", "invalid_format"),
        (2, "employment_type", "employees.import.unknown_code"),
        (2, "contract_ends_on", "employees.import.not_a_date"),
    }


async def test_what_cant_be_read_isnt_blamed_twice(importer: Importer) -> None:
    """Such as a team lead without a team, when it is the team's code that is wrong."""
    row = importer.person(1, team="NOWHERE", is_team_lead="yes")
    assert await importer.problems(row) == [(2, "team", "employees.import.unknown_code")]


async def test_follows_the_rules_of_the_form(
    importer: Importer,
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
) -> None:
    """What only the services know: the records' status, how they fit together, and who is there."""
    organization_id = profile_a.organization_id
    closed = await factories.departments.create(
        db_session, organization_id=organization_id, status="inactive"
    )
    elsewhere = await factories.departments.create(db_session, organization_id=organization_id)
    left = await factories.employees.placed_in(db_session, profile_a)
    await set_status(db_session, left.id, "left", date(2026, 6, 30))
    for each in (closed, elsewhere, left):
        await db_session.refresh(each)
    limited = await factories.types.create(
        db_session, organization_id=organization_id, requires_end_date=True
    )
    await db_session.commit()

    head = {"is_department_head": "yes"}
    rows = [
        importer.person(1, department=closed.code, team=None, job_position=None),
        importer.person(2, department=elsewhere.code, job_position=None),
        importer.person(3, manager=left.employee_code),
        importer.person(4, employee_code=importer.codes["manager"], manager=None),
        importer.person(5, team=None, is_team_lead="1"),
        importer.person(6, employment_type=limited.code),
        importer.person(7, **head),
        importer.person(8, **head),
        importer.person(9),
    ]
    assert await importer.problems(*rows) == [
        (2, "department", "inactive_reference"),
        (3, "team", "employees.placement_mismatch"),
        (4, "manager", "inactive_reference"),
        (5, "employee_code", "not_unique"),
        (6, "team", "required"),
        (7, "contract_ends_on", "required"),
        (9, "is_department_head", "not_unique"),
    ]


async def test_an_employee_is_in_the_file_once(importer: Importer) -> None:
    again = importer.person(2, employee_code="syn-i001")
    answer = await importer.check(importer.person(1), importer.person(3), again)
    assert problems_in(answer) == [(4, "employee_code", "employees.import.repeated_code")]
    assert answer["issues"][0]["message"] == "Row 2 has the same employee code."


async def test_nobody_reports_to_themselves_in_a_roundabout_way(importer: Importer) -> None:
    """Only those in the loop are to blame, not whoever reports to one of them."""
    rows = [
        importer.person(1, manager="SYN-I002"),
        importer.person(2, manager="SYN-I003"),
        importer.person(3, manager="SYN-I001"),
        importer.person(4, manager="SYN-I001"),
        importer.person(5, manager="SYN-I005"),
        importer.person(6, manager="SYN-I004"),
    ]
    cycle = "employees.reporting_cycle"
    assert await importer.problems(*rows) == [(line, "manager", cycle) for line in (2, 3, 4, 6)]


async def test_a_managers_problem_is_theirs_alone(importer: Importer) -> None:
    rows: list[Cells] = [
        importer.person(1, manager="SYN-I002", employment_type="NOTHING"),
        importer.person(2, branch="NOWHERE"),
        importer.person(3, manager="SYN-I004"),
        importer.person(4, team=None, is_team_lead="yes"),
    ]
    expected: list[Problem] = [
        (2, "employment_type", "employees.import.unknown_code"),
        (3, "branch", "employees.import.unknown_code"),
        (5, "team", "required"),
    ]
    assert await importer.problems(*rows) == expected


async def test_lists_the_first_hundred_problems(importer: Importer) -> None:
    rows = [importer.person(number, branch="NOWHERE") for number in range(1, MAX_ISSUES + 21)]
    answer = await importer.check(*rows)
    assert (answer["employees"], answer["issue_count"]) == (MAX_ISSUES + 20, MAX_ISSUES + 20)
    assert [issue["line"] for issue in answer["issues"]] == list(range(2, MAX_ISSUES + 2))


async def test_problems_are_in_the_callers_language(importer: Importer) -> None:
    row = importer.person(branch="NOWHERE", work_email="no", manager="SYN-I001")
    file_id = await importer.upload(row)
    answer = await importer.send(CHECK, file_id, headers={"Accept-Language": "ar"})
    messages = {issue["column"]: issue["message"] for issue in answer.json()["issues"]}
    assert messages == {
        "work_email": "صيغة هذه القيمة غير صحيحة.",
        "branch": "لا يوجد في المؤسسة سجل بهذا الكود.",
        "manager": "لا يمكن أن يتبع الموظف نفسه أو أحد الموظفين التابعين له.",
    }


async def test_another_organizations_codes_are_unknown(
    importer: Importer, db_session: AsyncSession, profile_b: ProfileRecords
) -> None:
    theirs = await placement_codes(db_session, profile_b)
    row = importer.person(1, employment_type=await employment_type_code(db_session, profile_b))
    unknown = "employees.import.unknown_code"
    assert set(await importer.problems(row | theirs)) == {
        (2, column, unknown) for column in (*theirs, "employment_type")
    }


async def test_a_record_that_is_inactive_by_now_stops_the_import(
    importer: Importer, db_session: AsyncSession, profile_a: ProfileRecords
) -> None:
    """The check was some time ago: the import looks again."""
    file_id = await importer.upload(importer.person(team=None, job_position=None))
    assert (await importer.check_file(file_id))["issue_count"] == 0
    statement = update(Department).where(Department.id == profile_a.department_id)
    await db_session.execute(statement.values(status="inactive"))
    await db_session.commit()
    refused = await importer.send(IMPORTS, file_id)
    assert error_code(refused) == (409, "employees.import_has_problems")


@BOTH
async def test_a_file_with_contracts_needs_their_permission_too(
    importer: Importer, grants: GrantTable, profile_a: ProfileRecords, url: str
) -> None:
    recruiter = caller_with(grants, profile_a.organization_id, CREATE)
    plain = await importer.upload(importer.person(1), caller=recruiter)
    assert (await importer.send(url, plain, recruiter)).is_success
    row = importer.person(2, contract_reference="SYN-C1", employment_type=importer.employment_type)
    with_contract = await importer.upload(row, caller=recruiter)
    refused = await importer.send(url, with_contract, recruiter)
    assert error_code(refused) == (403, "permission_denied")
    grants.grant(recruiter.user_id, profile_a.organization_id, CONTRACTS_MANAGE)
    assert (await importer.send(url, with_contract, recruiter)).is_success


@BOTH
async def test_takes_only_the_callers_own_upload_for_this(
    importer: Importer, hr_b: Caller, admin: Caller, profile_a: ProfileRecords, url: str
) -> None:
    row = importer.person()
    contract: dict[str, Any] = {
        "entity_type": "employees.contract",
        "entity_id": profile_a.contract_id,
    }
    files = [
        str(uuid.uuid7()),
        await importer.upload(row, caller=hr_b),
        # Their own, for another organization they work in.
        await importer.upload(row, caller=Caller(importer.hr.user_id, hr_b.organization_id)),
        await importer.upload(row, caller=Caller(admin.user_id, profile_a.organization_id)),
        await importer.upload(row, purpose="employees.paper"),
        await importer.upload(row, **contract),
        await importer.upload(row, status=FileStatus.RELEASED),
    ]
    for file_id in files:
        refused = await importer.send(url, file_id)
        assert error_code(refused) == (422, "validation_error")
        assert field_errors(refused) == {("file_id", "invalid_reference")}


@BOTH
async def test_waits_for_the_scan(importer: Importer, url: str) -> None:
    file_id = await importer.upload(importer.person(), status=FileStatus.PENDING_SCAN)
    assert error_code(await importer.send(url, file_id)) == (409, "conflict")


async def test_says_when_the_file_is_too_large_or_unreadable(importer: Importer) -> None:
    content = as_csv(importer.person())
    large = await importer.upload_bytes(content, size_bytes=MAX_BYTES + 1)
    answer: dict[str, Any] = await importer.check_file(large)
    assert (answer["employees"], answer["issue_count"]) == (0, 1)
    assert problems_in(answer) == [(None, None, "employees.import.too_large")]
    assert error_code(await importer.send(IMPORTS, large))[0] == 409
    exact = await importer.upload_bytes(content, size_bytes=MAX_BYTES)
    assert (await importer.check_file(exact))["issue_count"] == 0
    unreadable = await importer.upload_bytes("اسم".encode("cp1256"))
    assert problems_in(await importer.check_file(unreadable)) == [
        (None, None, "employees.import.not_utf8")
    ]
