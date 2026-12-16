"""The location check (D-104): off unless the organization turns it on, and no position is ever
kept."""

import json
from decimal import Decimal
from typing import Any, Final

import pytest
from sqlalchemy import select

from app.modules.approvals.tests.support import Person
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.permissions import LOCATION_FLAG
from app.modules.attendance.tests.support import Workforce, day
from app.modules.attendance.tests.timeclock import Timeclock
from app.shared.models.audit import AuditEvent
from app.shared.registries import get_registry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.api import error_code, field_errors
from tests.support.http import app_of

# Synthetic places: a plant, and somewhere about 11 km north of it.
PLANT: Final = {"latitude": 30.5, "longitude": 31.5, "accuracy_meters": 10}
AWAY: Final = {"latitude": 30.6, "longitude": 31.5, "accuracy_meters": 10}
NOWHERE: Final = {"latitude": 30.6, "longitude": 31.5, "accuracy_meters": 2500}


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    """At the office from Sunday to Thursday, and at home on Friday. Their organization has one
    location of its own with a position, far from these."""
    person, shift_id = await workforce.person(), await workforce.shift()
    week = await workforce.schedule(
        dict.fromkeys((7, 1, 2, 3, 4, 5), shift_id), {5: WorkMode.REMOTE}
    )
    await workforce.assigned(person, week, day(0))
    return person


@pytest.fixture
async def plant(workforce: Workforce) -> str:
    location_id = await workforce.location(
        code="PLANT", latitude=Decimal("30.5"), longitude=Decimal("31.5"), radius_meters=200
    )
    return str(location_id)


@pytest.fixture
def switched_on(timeclock: Timeclock) -> None:
    flag = FeatureFlagDefinition(LOCATION_FLAG.key, default=True)
    get_registry(app_of(timeclock.client)).feature_flags[flag.key] = flag


def test_it_starts_off() -> None:
    assert LOCATION_FLAG.default is False


async def test_while_it_is_off_whatever_is_sent_is_ignored(
    timeclock: Timeclock, person: Person, plant: str
) -> None:
    await timeclock.settings(location_required=True)
    state = await timeclock.checked(person, "0 08:00", position=AWAY)
    stay = state["open_stay"]
    assert state["location_check"] == "off"
    assert (stay["check_in_place"], stay["check_in_distance_meters"]) == (None, None)
    assert stay["business_location"] is None
    out = (await timeclock.check(person, "out", "0 16:00", position=AWAY)).json()
    assert out["day"]["attendance"]["stays"][0]["check_out_place"] is None


@pytest.mark.usefixtures("switched_on")
async def test_where_somebody_is_found(timeclock: Timeclock, person: Person, plant: str) -> None:
    other = await timeclock.workforce.location(code="OTHER")
    asked = await timeclock.state(person, "0 07:55")
    assert asked["location_check"] == "asked"
    # Where they are found goes before where they say they are.
    state = await timeclock.checked(
        person, "0 08:00", position=PLANT, business_location_id=str(other)
    )
    stay = state["open_stay"]
    assert (stay["check_in_place"], stay["check_in_distance_meters"]) == ("inside", None)
    assert stay["business_location"]["id"] == plant
    assert state["location_check"] == "asked"
    out = (await timeclock.check(person, "out", "0 16:00", position=AWAY)).json()
    [kept] = out["day"]["attendance"]["stays"]
    assert (kept["check_out_place"], kept["check_out_distance_meters"]) == ("outside", 11_119)
    assert kept["business_location"]["id"] == plant


@pytest.mark.usefixtures("switched_on")
@pytest.mark.parametrize(
    ("position", "place", "meters"),
    [(AWAY, "outside", 11_119), (NOWHERE, "unknown", None), (None, "unknown", None)],
)
async def test_it_is_only_noted_unless_the_organization_requires_it(
    timeclock: Timeclock,
    person: Person,
    plant: str,
    position: dict[str, float] | None,
    place: str,
    meters: int | None,
) -> None:
    state = await timeclock.checked(person, "0 08:00", position=position)
    stay = state["open_stay"]
    assert (stay["check_in_place"], stay["check_in_distance_meters"]) == (place, meters)
    assert stay["business_location"] is None


@pytest.mark.usefixtures("switched_on")
async def test_a_location_that_is_closed_is_compared_with_no_more(
    timeclock: Timeclock, person: Person, elsewhere: Workforce
) -> None:
    here = {"latitude": Decimal("30.5"), "longitude": Decimal("31.5"), "radius_meters": 200}
    await timeclock.workforce.location(status="inactive", **here)
    await elsewhere.location(**here)
    state = await timeclock.checked(person, "0 08:00", position=PLANT)
    stay = state["open_stay"]
    assert stay["check_in_place"] == "outside"
    assert stay["check_in_distance_meters"] > 70_000  # To the nearest one that is open.


@pytest.mark.usefixtures("switched_on", "plant")
async def test_where_it_is_required(timeclock: Timeclock, person: Person) -> None:
    await timeclock.settings(location_required=True)
    assert (await timeclock.state(person, "0 07:55"))["location_check"] == "required"
    for body, code in (
        ({"position": AWAY}, "outside_location"),
        ({"position": NOWHERE}, "location_required"),
        ({}, "location_required"),
        ({"position": PLANT, "work_mode": "remote"}, "remote_not_planned"),
    ):
        refused = await timeclock.check(person, "in", "0 08:00", **body)
        assert error_code(refused) == (409, f"attendance.{code}")
    assert await timeclock.stays(person) == []
    state = await timeclock.checked(person, "0 08:00", position=PLANT)
    # Nobody is kept from leaving.
    assert state["location_check"] == "asked"
    assert (await timeclock.check(person, "out", "0 16:00", position=AWAY)).status_code == 200


@pytest.mark.usefixtures("switched_on", "plant")
async def test_remote_work_has_no_place(timeclock: Timeclock, person: Person) -> None:
    await timeclock.settings(location_required=True)
    assert (await timeclock.state(person, "5 07:55"))["location_check"] == "asked"
    state = await timeclock.checked(person, "5 08:00", position=AWAY)
    assert state["open_stay"]["work_mode"] == "remote"
    assert state["open_stay"]["check_in_place"] is None
    assert state["location_check"] == "off"
    out = (await timeclock.check(person, "out", "5 12:00", position=AWAY)).json()
    assert out["day"]["attendance"]["stays"][0]["check_out_place"] is None
    # They came to the office that day after all: noted, and not required.
    here = await timeclock.checked(person, "5 13:00", work_mode="office", position=AWAY)
    assert here["open_stay"]["check_in_place"] == "outside"


@pytest.mark.usefixtures("switched_on", "plant")
async def test_the_position_is_kept_nowhere(timeclock: Timeclock, person: Person) -> None:
    """Not in the records, and not in the audit trail."""
    there = {"latitude": 30.50012345, "longitude": 31.50054321, "accuracy_meters": 7.125}
    await timeclock.checked(person, "0 08:00", position=there)
    assert (await timeclock.check(person, "out", "0 16:00", position=there)).status_code == 200
    statement = select(AuditEvent.changes).where(
        AuditEvent.organization_id == timeclock.workforce.organization_id,
        AuditEvent.entity_type.in_(("attendance.stay", "attendance.record")),
    )
    trail = [*(await timeclock.workforce.session.execute(statement)).scalars()]
    assert len(trail) == 4  # The day and its stay, and what the check-out changed of both.
    [stay] = await timeclock.stays(person)
    kept = {name: str(value) for name, value in vars(stay).items()}
    assert kept["check_in_place"] == kept["check_out_place"] == "inside"
    for text in (json.dumps(trail), json.dumps(kept)):
        for part in ("30.50", "31.50", "7.125", "latitude", "accuracy"):
            assert part not in text


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"latitude": 90.1}, "out_of_range"),
        ({"longitude": -180.1}, "out_of_range"),
        ({"accuracy_meters": -1}, "out_of_range"),
        ({"latitude": "north"}, "invalid_format"),
        ({"altitude": 3}, "unknown_field"),
    ],
)
async def test_a_position_is_one(
    timeclock: Timeclock, person: Person, change: dict[str, Any], code: str
) -> None:
    refused = await timeclock.check(person, "in", position=PLANT | change)
    assert field_errors(refused) == {(f"position.{next(iter(change))}", code)}
