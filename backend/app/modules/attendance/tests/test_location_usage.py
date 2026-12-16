"""A business location stays active while somebody is to work there (ARCHITECTURE §6.3, D-103).

`organizations` asks the check that `attendance` registers, without importing it.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.main import build_registry
from app.modules.attendance.tests.support import Workforce
from app.modules.employees.tests.api import set_status
from app.modules.organizations.interface import usage
from tests.support.api import error_code

TODAY = datetime.now(UTC).date()


async def _closing(client: httpx.AsyncClient, workforce: Workforce, location: Any) -> Any:
    caller = workforce.caller(await workforce.person(), "organizations.locations.manage")
    url = f"/api/v1/business-locations/{location}/actions/deactivate"
    return await client.post(url, headers=caller.headers, json={"version": 1})


@pytest.mark.parametrize(
    ("first", "last", "stays"),
    [(-9, None, True), (-9, 1, True), (5, 9, True), (-9, -2, False)],
    ids=["for-good", "still", "later", "over"],
)
@pytest.mark.parametrize("given", ["schedule", "shift"])
async def test_while_somebody_is_to_work_there(
    client: httpx.AsyncClient,
    workforce: Workforce,
    given: str,
    first: int,
    last: int | None,
    stays: bool,
) -> None:
    person, location = await workforce.person(), await workforce.location()
    start = TODAY + timedelta(days=first)
    end = TODAY + timedelta(days=last) if last is not None else None
    if given == "schedule":
        week = await workforce.week()
        await workforce.assigned(person, week, start, end, business_location_id=location)
    else:
        if end is None:
            end = TODAY + timedelta(days=1)
        shift_id = await workforce.shift()
        await workforce.given(person, shift_id, start, end, business_location_id=location)
    response = await _closing(client, workforce, location)
    if stays:
        assert error_code(response) == (409, "organizations.active_dependents")
    else:
        assert response.json()["status"] == "inactive", response.text


async def test_whoever_has_left_does_not_keep_it_open(
    client: httpx.AsyncClient, workforce: Workforce
) -> None:
    """Their schedule was for good, and nobody has to end it first."""
    person, location = await workforce.person(), await workforce.location()
    await workforce.assigned(person, await workforce.week(), TODAY, business_location_id=location)
    await set_status(workforce.session, person.employee_id, "left", left_on=TODAY)
    still = await _closing(client, workforce, location)
    assert error_code(still) == (409, "organizations.active_dependents")
    yesterday = TODAY - timedelta(days=1)
    await set_status(workforce.session, person.employee_id, "left", left_on=yesterday)
    assert (await _closing(client, workforce, location)).json()["status"] == "inactive"


def test_attendance_registers_the_check() -> None:
    registry = build_registry(("organizations", "employees", "calendar", "attendance"))
    assert len(registry.usage_checks[usage.BUSINESS_LOCATION]) == 1
