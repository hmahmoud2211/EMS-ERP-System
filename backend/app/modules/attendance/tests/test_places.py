"""Where a device is, compared with the business locations (D-104): no database, and synthetic
places."""

from decimal import Decimal
from typing import Final

import pytest

from app.modules.attendance.enums import PlaceResult
from app.modules.attendance.places import distance, find_place
from app.modules.attendance.schemas.checks import Position
from app.modules.organizations.interface import BusinessLocation

# A degree of latitude is about 111 km, so 0.001 is about 111 m.
NORTH: Final = 0.001


def location(
    code: str, latitude: str = "30", longitude: str = "31", radius: int = 100
) -> BusinessLocation:
    return BusinessLocation(
        code=code,
        latitude=Decimal(latitude),
        longitude=Decimal(longitude),
        radius_meters=radius,
    )


def position(steps: float = 0, accuracy: float = 0) -> Position:
    """`steps` of about 111 m north of the location."""
    return Position(latitude=30 + steps * NORTH, longitude=31, accuracy_meters=accuracy)


def test_the_distance_over_the_surface() -> None:
    assert distance(position(1), location("A")) == pytest.approx(111.2, abs=0.1)
    cairo = Position(latitude=30.0444, longitude=31.2357, accuracy_meters=5)
    alexandria = location("ALEX", "31.2001", "29.9187")
    assert distance(cairo, alexandria) == pytest.approx(179_700, rel=0.005)
    other_side = Position(latitude=-30, longitude=-149, accuracy_meters=5)
    assert distance(other_side, location("A")) == pytest.approx(20_015_000, rel=0.001)


@pytest.mark.parametrize(
    ("steps", "accuracy", "result", "meters"),
    [
        (0, 5, PlaceResult.INSIDE, None),
        (0.89, 0, PlaceResult.INSIDE, None),
        (0.91, 0, PlaceResult.OUTSIDE, 101),
        # The device's own doubt is given to the person, as far as it is trusted.
        (0.91, 5, PlaceResult.INSIDE, None),
        (1.7, 95, PlaceResult.INSIDE, None),
        (1.9, 100, PlaceResult.OUTSIDE, 211),
        (1.7, 5000, PlaceResult.INSIDE, None),
        # One that doubts more doesn't show that they are outside.
        (1.9, 101, PlaceResult.UNKNOWN, None),
        (1.9, 200, PlaceResult.UNKNOWN, None),
        (50, 5000, PlaceResult.UNKNOWN, None),
        (50, 10, PlaceResult.OUTSIDE, 5560),
    ],
)
def test_inside_outside_or_unknown(
    steps: float, accuracy: float, result: PlaceResult, meters: int | None
) -> None:
    here = location("A")
    found = find_place(position(steps, accuracy), [here])
    assert (found.result, found.distance_meters) == (result, meters)
    assert found.location is (here if result is PlaceResult.INSIDE else None)


def test_of_several_the_nearest_one_they_are_in() -> None:
    near = location("SMALL", radius=20)
    around = location("LARGE", "30.002", radius=1000)
    assert find_place(position(0.1), [around, near]).location is near
    # The small one is nearer, and they aren't in it.
    assert find_place(position(0.5), [near, around]).location is around
    far = find_place(position(-30), [around, near])
    assert (far.result, far.distance_meters) == (PlaceResult.OUTSIDE, 3336)


def test_nothing_to_compare_is_unknown() -> None:
    assert find_place(None, [location("A")]).result is PlaceResult.UNKNOWN
    assert find_place(position(), []).result is PlaceResult.UNKNOWN
