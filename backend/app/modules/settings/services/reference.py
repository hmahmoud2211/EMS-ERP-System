"""The time zones a person can choose (D-083).

The validator accepts every name the server's time-zone database knows, aliases and legacy names
included. A list to choose from offers only the canonical `Area/City` names, plus UTC.
"""

from functools import cache
from typing import Final
from zoneinfo import available_timezones

AREAS: Final = frozenset(
    {
        "Africa",
        "America",
        "Antarctica",
        "Arctic",
        "Asia",
        "Atlantic",
        "Australia",
        "Europe",
        "Indian",
        "Pacific",
    }
)


@cache
def selectable_time_zones() -> tuple[str, ...]:
    names = {name for name in available_timezones() if name.split("/", 1)[0] in AREAS}
    return ("UTC", *sorted(names - {"UTC"}))
