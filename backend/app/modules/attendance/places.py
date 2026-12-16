"""Where a device says it is, compared with the business locations (D-104): plain arithmetic, with
no database of its own. The position is used here and nowhere else: what is kept is whether it was
inside one, which one, and how far it was when it wasn't.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Final

from app.modules.attendance.enums import PlaceResult
from app.modules.attendance.schemas.checks import Position
from app.modules.organizations.interface import BusinessLocation

# Up to this much, in meters, a device's own doubt is given to the person. One that doubts more
# doesn't show that somebody is outside.
TRUSTED_ACCURACY: Final = 100
_EARTH_RADIUS: Final = 6_371_000


@dataclass(frozen=True, slots=True)
class FoundPlace:
    result: PlaceResult
    # Where they are, when inside.
    location: BusinessLocation | None = None
    # To the nearest one, when outside.
    distance_meters: int | None = None


def find_place(position: Position | None, locations: Iterable[BusinessLocation]) -> FoundPlace:
    """`locations` all have coordinates. Inside several of them, the nearest one counts."""
    if position is None:
        return FoundPlace(PlaceResult.UNKNOWN)
    near = sorted(
        ((distance(position, each), each) for each in locations), key=lambda pair: pair[0]
    )
    doubt = min(position.accuracy_meters, TRUSTED_ACCURACY)
    for meters, location in near:
        if location.radius_meters is not None and meters <= location.radius_meters + doubt:
            return FoundPlace(PlaceResult.INSIDE, location)
    if not near or position.accuracy_meters > TRUSTED_ACCURACY:
        return FoundPlace(PlaceResult.UNKNOWN)
    return FoundPlace(PlaceResult.OUTSIDE, distance_meters=round(near[0][0]))


def distance(position: Position, location: BusinessLocation) -> float:
    """In meters, over the surface (the haversine formula)."""
    here = radians(position.latitude), radians(position.longitude)
    there = radians(float(location.latitude or 0)), radians(float(location.longitude or 0))
    across = sin((there[0] - here[0]) / 2) ** 2
    along = cos(here[0]) * cos(there[0]) * sin((there[1] - here[1]) / 2) ** 2
    return 2 * _EARTH_RADIUS * asin(min(1.0, sqrt(across + along)))
