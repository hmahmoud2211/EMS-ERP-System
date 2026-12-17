"""Database rules of leave (DATABASE_SCHEMA §15, D-107)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import Workforce, day
from app.modules.leave.models import (
    LeaveDay,
    LeaveLedgerEntry,
    LeavePolicy,
    LeavePolicyStep,
    LeaveRequest,
    LeaveSettings,
    LeaveType,
)
from app.modules.leave.services.types import LeaveTypeService
from app.modules.leave.tests.desk import NEW_YEAR, Desk
from tests.support.constraints import insert, schema_names, violated_constraint

D = Decimal


def record(of: Workforce, model: Any, **values: Any) -> Any:
    return model(id=uuid.uuid7(), organization_id=of.organization_id, **values)


def request(of: Workforce, employee_id: uuid.UUID, type_id: uuid.UUID, **values: Any) -> Any:
    defaults: dict[str, Any] = {
        "number": f"LVE-{uuid.uuid4().hex[:8]}",
        "origin": "request",
        "status": "approved",
        "starts_on": day(0),
        "ends_on": day(3),
        "days": D(4),
        "file_ids": [],
    }
    keys = {"employee_id": employee_id, "leave_type_id": type_id}
    return record(of, LeaveRequest, **keys, **(defaults | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "name_present"),
        ({"status": "lost"}, "status"),
        ({"day_count": "weeks"}, "day_count"),
    ],
)
async def test_type_rules(workforce: Workforce, values: dict[str, Any], constraint: str) -> None:
    leave_type = record(workforce, LeaveType, **({"code": "X", "name_en": "X"} | values))
    violated = await violated_constraint(workforce.session, leave_type)
    assert violated == f"ck_leave_types_{constraint}"


async def test_a_type_is_taken_off_another(workforce: Workforce) -> None:
    leave_type = record(workforce, LeaveType, code="X", name_en="X")
    leave_type.also_deducts_from_id = leave_type.id
    violated = await violated_constraint(workforce.session, leave_type)
    assert violated == "ck_leave_types_deducts_from_another"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"ends_on": date(2026, 12, 31)}, "in_order"),
        ({"accrual": "daily"}, "accrual"),
        ({"accrual": None, "carryover_max_days": D(1)}, "carryover_of_a_balance"),
        ({"accrual": None, "carryover_expires_after_months": 1}, "carryover_of_a_balance"),
        ({"carryover_max_days": D(-1)}, "carryover_max_days_range"),
        ({"carryover_expires_after_months": 12}, "carryover_expires_after_months_range"),
        ({"notice_days": -1}, "notice_days_range"),
        ({"backdated_days": 366}, "backdated_days_range"),
        ({"notice_days": 1, "backdated_days": 1}, "notice_or_backdated"),
        ({"max_days_per_request": D(0)}, "max_days_per_request_positive"),
        ({"available_after_months": -1}, "available_after_months_range"),
        ({"document_after_days": -1}, "document_after_days_range"),
    ],
)
async def test_policy_rules(desk: Desk, values: dict[str, Any], constraint: str) -> None:
    terms = {"leave_type_id": await desk.leave_type(), "starts_on": NEW_YEAR, "accrual": "yearly"}
    policy = record(desk.workforce, LeavePolicy, **(terms | values))
    violated = await violated_constraint(desk.workforce.session, policy)
    assert violated == f"ck_leave_policies_{constraint}"


async def test_two_policies_never_share_a_day(desk: Desk) -> None:
    """For the organization, or for one branch; but one of each may."""
    annual, workforce = await desk.leave_type(), desk.workforce
    await desk.policy(annual, ends_on=date(2027, 6, 30))

    def policy(**values: Any) -> Any:
        return record(workforce, LeavePolicy, leave_type_id=annual, accrual="yearly", **values)

    taken = policy(starts_on=date(2027, 6, 30))
    violated = await violated_constraint(workforce.session, taken)
    assert violated == "ex_leave_policies_no_overlap"
    await insert(workforce.session, policy(starts_on=date(2027, 7, 1)))
    branch_id = workforce.records.branch_id
    await insert(workforce.session, policy(starts_on=NEW_YEAR, branch_id=branch_id))
    again = policy(starts_on=date(2028, 1, 1), branch_id=branch_id)
    violated = await violated_constraint(workforce.session, again)
    assert violated == "ex_leave_policies_no_overlap"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [({"after_months": -1}, "after_months_range"), ({"days": D(367)}, "days_range")],
)
async def test_step_rules(desk: Desk, values: dict[str, Any], constraint: str) -> None:
    policy_id = await desk.policy(await desk.leave_type())
    keys = {"organization_id": desk.organization_id, "leave_policy_id": policy_id}
    step = LeavePolicyStep(**keys, **({"after_months": 12, "days": D(1)} | values))
    violated = await violated_constraint(desk.workforce.session, step)
    assert violated == f"ck_leave_policy_steps_{constraint}"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"ends_on": day(-1)}, "in_order"),
        ({"ends_on": day(0), "starts_midday": True, "ends_midday": True}, "not_empty"),
        ({"days": D(-1)}, "days_not_negative"),
        ({"origin": "dream"}, "origin"),
        ({"status": "lost"}, "status"),
    ],
)
async def test_request_rules(
    desk: Desk, person: Person, values: dict[str, Any], constraint: str
) -> None:
    leave = request(desk.workforce, person.employee_id, await desk.leave_type(), **values)
    violated = await violated_constraint(desk.workforce.session, leave)
    assert violated == f"ck_leave_requests_{constraint}"


async def test_nobody_is_on_two_leaves_at_once(desk: Desk, person: Person) -> None:
    """Half days can meet at midday. What was rejected or cancelled keeps no days."""
    annual, workforce = await desk.leave_type(), desk.workforce
    of = (workforce, person.employee_id, annual)
    await insert(workforce.session, request(*of, ends_midday=True))
    values: dict[str, Any]
    for values in (
        {"starts_on": day(3), "ends_on": day(4)},
        {"starts_on": day(0), "ends_on": day(0), "status": "returned"},
        {"starts_on": day(-1), "ends_on": day(9), "status": "in_review"},
    ):
        violated = await violated_constraint(workforce.session, request(*of, **values))
        assert violated == "ex_leave_requests_no_overlap", values
    for values in (
        {"starts_on": day(3), "ends_on": day(4), "starts_midday": True},
        {"status": "cancelled"},
        {"status": "rejected"},
    ):
        await insert(workforce.session, request(*of, **values))
    colleague = await desk.person()
    await insert(workforce.session, request(workforce, colleague.employee_id, annual))


async def test_days_of_a_leave_are_whole_or_half(desk: Desk, person: Person) -> None:
    leave = request(desk.workforce, person.employee_id, await desk.leave_type())
    await insert(desk.workforce.session, leave)
    keys = {"organization_id": desk.organization_id, "leave_request_id": leave.id}
    wrong = LeaveDay(**keys, leave_date=day(0), part="full", days=D("0.3"))
    violated = await violated_constraint(desk.workforce.session, wrong)
    assert violated == "ck_leave_days_half_or_whole"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"days": D(0)}, "days_not_zero"),
        ({"kind": "gift"}, "kind"),
        ({"kind": "usage"}, "usage_of_a_request"),
        ({"kind": "adjustment"}, "reason_of_an_adjustment"),
        ({"reason": "Synthetic"}, "reason_of_an_adjustment"),
    ],
)
async def test_ledger_rules(
    desk: Desk, person: Person, values: dict[str, Any], constraint: str
) -> None:
    terms = {
        "employee_id": person.employee_id,
        "leave_type_id": await desk.leave_type(),
        "kind": "accrual",
        "effective_on": NEW_YEAR,
        "days": D(1),
    }
    entry = record(desk.workforce, LeaveLedgerEntry, **(terms | values))
    violated = await violated_constraint(desk.workforce.session, entry)
    assert violated == f"ck_leave_ledger_entries_{constraint}"


@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        ("UPDATE leave_ledger_entries SET days = 100", "append-only"),
        ("DELETE FROM leave_ledger_entries", "append-only"),
        ("TRUNCATE leave_ledger_entries", "permission denied"),
    ],
)
async def test_the_ledger_is_only_ever_added_to(
    desk: Desk, person: Person, change: str, refusal: str
) -> None:
    annual = await desk.annual()
    session = desk.workforce.session
    with pytest.raises(DBAPIError, match=refusal):
        async with session.begin_nested():
            await session.execute(text(change))
    assert await desk.ledger(person, annual) == {"accrual": [(NEW_YEAR, D(24))]}


async def test_one_row_of_settings(workforce: Workforce) -> None:
    await insert(workforce.session, record(workforce, LeaveSettings))
    violated = await violated_constraint(workforce.session, record(workforce, LeaveSettings))
    assert violated == "uq_leave_settings_organization_id"


async def test_everything_belongs_to_one_organization(
    desk: Desk, person: Person, elsewhere: Workforce
) -> None:
    workforce, annual = desk.workforce, await desk.leave_type()
    their_person = await elsewhere.person()
    theirs = record(elsewhere, LeaveType, code="X", name_en="X")
    await insert(workforce.session, theirs)
    own = {"employee_id": person.employee_id, "leave_type_id": annual}
    entry = own | {"kind": "accrual", "effective_on": NEW_YEAR, "days": D(1)}
    terms: dict[str, Any] = {
        "leave_type_id": annual,
        "starts_on": NEW_YEAR,
        "accrual": "yearly",
    }
    for foreign in (
        record(workforce, LeaveType, code="Y", name_en="Y", also_deducts_from_id=theirs.id),
        record(workforce, LeavePolicy, **(terms | {"leave_type_id": theirs.id})),
        record(workforce, LeavePolicy, **terms, branch_id=elsewhere.records.branch_id),
        request(workforce, their_person.employee_id, annual),
        request(workforce, person.employee_id, theirs.id),
        record(workforce, LeaveLedgerEntry, **(entry | {"employee_id": their_person.employee_id})),
        record(workforce, LeaveLedgerEntry, **(entry | {"leave_type_id": theirs.id})),
    ):
        assert (await violated_constraint(workforce.session, foreign)).startswith("fk_")


async def test_the_steps_go_with_their_policy(desk: Desk) -> None:
    policy_id = await desk.policy(await desk.leave_type())
    session = desk.workforce.session
    await session.delete(await session.get_one(LeavePolicy, policy_id))
    await session.flush()
    left = select(func.count()).where(LeavePolicyStep.leave_policy_id == policy_id)
    assert (await session.execute(left)).scalar_one() == 0


def test_every_mapped_constraint_exists() -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(LeaveTypeService.constraints) <= schema_names()
