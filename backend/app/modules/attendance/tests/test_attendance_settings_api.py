"""How an organization counts attendance, over the API (D-104)."""

from typing import Any, Final

import pytest

from app.modules.attendance.permissions import POLICIES_MANAGE, VIEW
from app.modules.attendance.tests.support import Workforce
from app.modules.attendance.tests.timeclock import SETTINGS, Timeclock
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

DEFAULTS: Final[dict[str, Any]] = {
    "late_grace_minutes": 0,
    "early_leave_grace_minutes": 0,
    "absences_from": None,
    "correction_days": 31,
    "offline_hours": 72,
    "location_required": False,
}


@pytest.fixture
async def hr(workforce: Workforce) -> Caller:
    return workforce.caller(await workforce.person(), POLICIES_MANAGE, VIEW)


async def test_nothing_is_decided_for_an_organization(timeclock: Timeclock, hr: Caller) -> None:
    """No grace, no absences, and no location asked for (D-099)."""
    response = await timeclock.client.get(SETTINGS, headers=hr.headers)
    assert (response.status_code, response.json()) == (200, DEFAULTS)


async def test_they_are_replaced_as_a_whole(
    timeclock: Timeclock, hr: Caller, elsewhere: Workforce
) -> None:
    chosen = DEFAULTS | {
        "late_grace_minutes": 10,
        "absences_from": "2027-03-07",
        "correction_days": 5,
        "location_required": True,
    }
    for body in (chosen, DEFAULTS | {"offline_hours": 12}):
        response = await timeclock.client.put(SETTINGS, headers=hr.headers, json=body)
        assert (response.status_code, response.json()) == (200, body)
        read = await timeclock.client.get(SETTINGS, headers=hr.headers)
        assert read.json() == body
    other = elsewhere.caller(await elsewhere.person(), VIEW)
    assert (await timeclock.client.get(SETTINGS, headers=other.headers)).json() == DEFAULTS


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("late_grace_minutes", -1, "out_of_range"),
        ("late_grace_minutes", 241, "out_of_range"),
        ("early_leave_grace_minutes", 241, "out_of_range"),
        ("correction_days", 0, "out_of_range"),
        ("correction_days", 367, "out_of_range"),
        ("offline_hours", 0, "out_of_range"),
        ("offline_hours", 337, "out_of_range"),
        ("absences_from", "soon", "invalid_format"),
        ("location_required", None, "invalid_format"),
        ("rate", 1, "unknown_field"),
    ],
)
async def test_what_they_take(
    timeclock: Timeclock, hr: Caller, field: str, value: Any, code: str
) -> None:
    body = DEFAULTS | {field: value}
    response = await timeclock.client.put(SETTINGS, headers=hr.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {(field, code)}


async def test_all_of_them_each_time(timeclock: Timeclock, hr: Caller) -> None:
    response = await timeclock.client.put(SETTINGS, headers=hr.headers, json={})
    assert field_errors(response) == {(name, "required") for name in DEFAULTS}


async def test_only_for_the_whole_organization(timeclock: Timeclock, workforce: Workforce) -> None:
    manager = workforce.caller(await workforce.person(), POLICIES_MANAGE, scope=DataScope.BRANCH)
    refused = await timeclock.client.put(SETTINGS, headers=manager.headers, json=DEFAULTS)
    assert error_code(refused) == (403, "permission_denied")
