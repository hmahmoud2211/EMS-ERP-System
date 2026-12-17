"""Sending a week for approval, with the real approval engine, and opening it again (D-109). It is a
Thursday in March, 17:00, in a week that began on Sunday."""

import uuid
from typing import Any

import pytest
from sqlalchemy import select

from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.tests.support import Person, approval_of
from app.modules.attendance.tests.support import at
from app.modules.settings.models import DocumentSequenceCounter
from app.modules.timesheets.permissions import REOPEN, VIEW
from app.modules.timesheets.tests.support import OWN_SHEETS, SHEETS, Office, worked
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def facts_of(office: Office, sheet: dict[str, Any]) -> dict[str, int]:
    """What the module tells its workflow's conditions."""
    instance = await approval_of(office.agenda.session, uuid.UUID(sheet["id"]))
    return {name: int(instance.facts[name]) for name in ("minutes", "days_late")}


async def approvals_of(office: Office, sheet: dict[str, Any]) -> list[str]:
    """The status of each approval it had, oldest first."""
    statement = (
        select(WorkflowInstance.status)
        .where(WorkflowInstance.entity_id == uuid.UUID(sheet["id"]))
        .order_by(WorkflowInstance.id)
    )
    return list((await office.agenda.session.execute(statement)).scalars())


async def test_a_week_is_sent_and_approved(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    draft = await office.saved(person, worked(activity, 0), worked(activity, 1, 90))
    sheet = await office.done(person, draft, "submit")
    assert (sheet["number"], sheet["status"], sheet["minutes"]) == (
        "TSH-2027-00001",
        "in_review",
        570,
    )
    assert sheet["approval"]["status"] == "in_review"
    assert sheet["version"] > draft["version"]
    assert await facts_of(office, sheet) == {"minutes": 570, "days_late": 0}
    # The approver reads it with no other permission, while they are asked.
    assert (await office.read(approver, sheet))["entries"] == sheet["entries"]
    assert (await office.decide(approver)).status_code == 200
    after = await office.read(person, sheet)
    assert (after["status"], after["approval"]["status"]) == ("approved", "approved")
    assert after["decided_at"] == "2027-03-11T15:00:00Z"


async def test_a_late_sheet_says_so_to_its_workflow(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    """The week was over on Saturday, and it is the Tuesday after."""
    office.now = at("9 09:00")
    sheet = await office.sent(person, worked(activity, 4))
    assert await facts_of(office, sheet) == {"minutes": 480, "days_late": 3}


async def test_an_empty_week_is_not_sent(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    sheet = await office.saved(person, worked(activity))
    sheet = await office.saved(person, version=sheet["version"])
    refused = await office.act(person, sheet, "submit")
    assert error_code(refused) == (409, "timesheets.empty")


async def test_nothing_is_sent_where_nobody_approves(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    """No request type does it here yet. No number is used up either."""
    sheet = await office.saved(person, worked(activity))
    refused = await office.act(person, sheet, "submit")
    assert error_code(refused) == (409, "timesheets.approval_unavailable")
    assert await office.read(person, sheet) == sheet
    used = select(DocumentSequenceCounter).where(
        DocumentSequenceCounter.organization_id == office.organization_id
    )
    assert (await office.agenda.session.execute(used)).first() is None


async def test_one_of_several_request_types_is_named(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    other = await office.approved_by(await office.person())
    sheet = await office.saved(person, worked(activity))
    refused = await office.act(person, sheet, "submit")
    assert field_errors(refused) == {("request_type_id", "required")}
    await office.done(person, sheet, "submit", request_type_id=str(other))
    instance = await approval_of(office.agenda.session, uuid.UUID(sheet["id"]))
    assert instance.request_type_id == other


async def test_a_returned_sheet_goes_back_to_whoever_returned_it(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    sheet = await office.sent(person, worked(activity))
    await office.decide(approver, "return")
    returned = await office.read(person, sheet)
    assert (returned["status"], returned["decided_at"]) == ("returned", None)
    assert (await office.week(person))["can_change"] is True
    corrected = await office.saved(person, worked(activity, 0, 420), version=returned["version"])
    assert corrected["status"] == "returned"
    again = await office.done(person, corrected, "submit")
    assert (again["status"], again["number"]) == ("in_review", sheet["number"])
    assert await facts_of(office, sheet) == {"minutes": 420, "days_late": 0}
    assert (await office.decide(approver)).status_code == 200
    assert (await office.read(person, sheet))["status"] == "approved"
    assert await approvals_of(office, sheet) == ["approved"]


async def test_a_rejected_sheet_can_still_be_corrected(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    """The week needs one, and has no other: it begins an approval of its own."""
    sheet = await office.sent(person, worked(activity))
    await office.decide(approver, "reject")
    rejected = await office.read(person, sheet)
    assert rejected["status"] == "rejected"
    assert rejected["decided_at"] is not None
    corrected = await office.saved(person, worked(activity, 0, 60), version=rejected["version"])
    again = await office.done(person, corrected, "submit")
    assert (again["status"], again["number"], again["decided_at"]) == (
        "in_review",
        sheet["number"],
        None,
    )
    assert (await office.decide(approver)).status_code == 200
    assert (await office.read(person, sheet))["status"] == "approved"
    assert await approvals_of(office, sheet) == ["rejected", "approved"]


@pytest.mark.parametrize("returned", [False, True])
async def test_a_withdrawn_sheet_is_a_draft_again(
    office: Office, person: Person, approver: Person, activity: uuid.UUID, returned: bool
) -> None:
    sheet = await office.sent(person, worked(activity))
    if returned:
        await office.decide(approver, "return")
        sheet = await office.read(person, sheet)
    draft = await office.done(person, sheet, "withdraw", comment="Synthetic")
    assert (draft["status"], draft["number"]) == ("draft", sheet["number"])
    changed = await office.saved(person, worked(activity, 1), version=draft["version"])
    again = await office.done(person, changed, "submit")
    assert (again["status"], again["number"]) == ("in_review", sheet["number"])
    assert await approvals_of(office, sheet) == ["cancelled", "in_review"]


async def test_a_workflow_may_keep_what_was_sent(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    approver = await office.person()
    await office.approved_by(approver, cancellable=False)
    sheet = await office.sent(person, worked(activity))
    refused = await office.act(person, sheet, "withdraw")
    assert refused.status_code == 409
    assert (await office.read(person, sheet))["status"] == "in_review"


async def test_what_each_status_allows(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    draft = await office.saved(person, worked(activity))
    refused = await office.act(person, draft, "withdraw")
    assert error_code(refused) == (409, "invalid_state_transition")
    stale = await office.act(person, draft | {"version": draft["version"] + 1}, "submit")
    assert error_code(stale) == (409, "version_conflict")
    sheet = await office.done(person, draft, "submit")
    refused = await office.act(person, sheet, "submit")
    assert error_code(refused) == (409, "invalid_state_transition")
    await office.decide(approver)
    sheet = await office.read(person, sheet)
    for action in ("submit", "withdraw"):
        refused = await office.act(person, sheet, action)
        assert error_code(refused) == (409, "invalid_state_transition")


async def test_only_its_employee_sends_a_sheet(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    sheet = await office.sent(person, worked(activity))
    await office.decide(approver, "return")
    sheet = await office.read(person, sheet)
    for action in ("submit", "withdraw"):
        refused = await office.act(hr, sheet, action)
        assert error_code(refused) == (403, "permission_denied")


async def test_a_draft_is_its_employees_alone(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    """Before it is sent, after it is withdrawn, and once it was opened again."""
    draft = await office.saved(person, worked(activity))

    async def seen(caller: Caller | Person) -> tuple[int, int]:
        headers = office.caller(caller).headers
        response = await office.client.get(f"{SHEETS}/{draft['id']}", headers=headers)
        sheets = await office.client.get(SHEETS, headers=hr.headers)
        return response.status_code, len(sheets.json()["items"])

    assert await seen(hr) == (404, 0)
    sheet = await office.done(person, draft, "submit")
    assert await seen(hr) == (200, 1)
    assert await seen(approver) == (200, 1)
    assert await seen(await office.person()) == (404, 1)
    await office.done(person, sheet, "withdraw")
    assert await seen(hr) == (404, 0)
    sheet = await office.approved(person, approver, worked(activity))
    assert await seen(hr) == (200, 1)
    await office.done(hr, sheet, "reopen", reason="Synthetic")
    assert await seen(hr) == (404, 0)
    assert await seen(approver) == (404, 0)
    assert await seen(person) == (200, 0)


async def test_the_list_of_those_that_were_sent(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    colleague = await office.person()
    first = await office.approved(person, approver, worked(activity))
    second = await office.sent(colleague, worked(activity, 1, 60))
    listed = (await office.get(SHEETS, hr, sort="created_at"))["items"]
    assert [(each["id"], each["minutes"], each["employee"]["id"]) for each in listed] == [
        (first["id"], 480, str(person.employee_id)),
        (second["id"], 60, str(colleague.employee_id)),
    ]
    for params, expected in (
        ({"status": "approved"}, first),
        ({"employee_id": str(colleague.employee_id)}, second),
        ({"q": second["number"]}, second),
    ):
        [found] = (await office.get(SHEETS, hr, **params))["items"]
        assert found["id"] == expected["id"], params
    own = (await office.get(OWN_SHEETS, person))["items"]
    assert [each["id"] for each in own] == [first["id"]]


async def test_an_approved_sheet_is_opened_again_by_somebody_else(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    sheet = await office.approved(person, approver, worked(activity))
    draft = await office.done(hr, sheet, "reopen", reason="  Synthetic reason ")
    assert (draft["status"], draft["reopen_reason"]) == ("draft", "Synthetic reason")
    assert (draft["decided_at"], draft["number"]) == (None, sheet["number"])
    own = await office.read(person, sheet)
    assert own["reopen_reason"] == "Synthetic reason"
    changed = await office.saved(person, worked(activity, 2), version=own["version"])
    assert changed["reopen_reason"] == "Synthetic reason"
    again = await office.done(person, changed, "submit")
    assert (again["status"], again["reopen_reason"]) == ("in_review", None)
    assert (await office.decide(approver)).status_code == 200
    assert await approvals_of(office, sheet) == ["approved", "approved"]


async def test_nobody_opens_their_own_sheet_again(
    office: Office, person: Person, approver: Person, activity: uuid.UUID
) -> None:
    sheet = await office.approved(person, approver, worked(activity))
    refused = await office.act(
        office.agenda.caller(person, VIEW, REOPEN), sheet, "reopen", reason="Synthetic"
    )
    assert error_code(refused) == (403, "timesheets.own_sheet")


async def test_only_an_approved_sheet_is_opened_again(
    office: Office, person: Person, approver: Person, hr: Caller, activity: uuid.UUID
) -> None:
    sheet = await office.sent(person, worked(activity))
    refused = await office.act(hr, sheet, "reopen", reason="Synthetic")
    assert error_code(refused) == (409, "invalid_state_transition")
    await office.decide(approver)
    stale = await office.act(hr, sheet, "reopen", reason="Synthetic")
    assert error_code(stale) == (409, "version_conflict")
    for reason in (None, "  "):
        without = await office.act(hr, await office.read(hr, sheet), "reopen", reason=reason)
        assert {name for name, _ in field_errors(without)} == {"reason"}
