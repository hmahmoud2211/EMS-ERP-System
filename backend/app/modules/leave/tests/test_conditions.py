"""What a policy asks of a leave (D-107). The numbers are nobody's policy."""

from datetime import date
from decimal import Decimal
from typing import Final

import pytest

from app.core.exceptions import FieldErrorCode
from app.modules.leave.conditions import Refusal, refused_by_dates, refused_by_days
from app.modules.leave.counting import LeaveSpan
from app.modules.leave.exceptions import LeaveError
from app.modules.leave.tests.rules import LONG_AGO, rule

TODAY: Final = date(2027, 3, 7)
D = Decimal


def _from(day: int) -> LeaveSpan:
    return LeaveSpan(date(2027, 3, day), date(2027, 3, 31))


@pytest.mark.parametrize(
    ("terms", "day", "code", "earliest"),
    [
        ({}, 7, None, None),
        ({}, 6, LeaveError.TOO_LATE, "2027-03-07"),
        ({"notice_days": 3}, 10, None, None),
        ({"notice_days": 3}, 9, LeaveError.TOO_SOON, "2027-03-10"),
        ({"backdated_days": 3}, 4, None, None),
        ({"backdated_days": 3}, 3, LeaveError.TOO_LATE, "2027-03-04"),
    ],
)
def test_a_leave_is_asked_for_in_time(
    terms: dict[str, int], day: int, code: LeaveError | None, earliest: str | None
) -> None:
    refusal = refused_by_dates(_from(day), rule(**terms), LONG_AGO, TODAY)
    if code is None:
        assert refusal is None
    else:
        assert refusal == Refusal(code, "starts_on", {"min": earliest})


def test_a_type_may_need_some_months_of_service_first() -> None:
    waiting = rule(available_after_months=6)
    joined_on = date(2026, 9, 20)
    refusal = refused_by_dates(_from(19), waiting, joined_on, TODAY)
    assert refusal == Refusal(LeaveError.WAITING_PERIOD, "starts_on", {"min": "2027-03-20"})
    assert refused_by_dates(_from(20), waiting, joined_on, TODAY) is None


def test_nobody_asks_without_a_policy() -> None:
    assert refused_by_dates(_from(10), None, LONG_AGO, TODAY) == Refusal(LeaveError.NO_POLICY)


def test_a_leave_may_have_a_longest_length() -> None:
    limited = rule(max_days_per_request=D("10.00"))
    assert refused_by_days(D(10), limited, has_document=False) is None
    refusal = refused_by_days(D("10.5"), limited, has_document=False)
    assert refusal == Refusal(LeaveError.TOO_LONG, "ends_on", {"max": "10"})


def test_a_longer_leave_may_need_a_document() -> None:
    strict = rule(document_after_days=2)
    assert refused_by_days(D(2), strict, has_document=False) is None
    assert refused_by_days(D("2.5"), strict, has_document=True) is None
    refusal = refused_by_days(D("2.5"), strict, has_document=False)
    assert refusal is not None
    assert (refusal.code, refusal.where) == (LeaveError.DOCUMENT_REQUIRED, "file_ids")
    always = rule(document_after_days=0)
    assert refused_by_days(D("0.5"), always, has_document=False) is not None


def test_a_refusal_names_the_field_and_its_bound() -> None:
    error = Refusal(LeaveError.TOO_SOON, "starts_on", {"min": "2027-03-10"}).error()
    assert (error.code, error.status_code) == (LeaveError.TOO_SOON, 409)
    [detail] = error.details
    assert (detail.field, detail.code) == ("starts_on", FieldErrorCode.OUT_OF_RANGE)
    assert detail.params == {"min": "2027-03-10"}
    [missing] = Refusal(LeaveError.DOCUMENT_REQUIRED, "file_ids").error().details
    assert missing.code == FieldErrorCode.REQUIRED
    assert Refusal(LeaveError.OVERLAP).error().details == []
