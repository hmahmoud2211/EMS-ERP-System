"""Reusable request field types. Validation failures map to field codes in error_handlers.py."""

import unicodedata
from datetime import date, time
from functools import cache
from typing import Annotated
from zoneinfo import available_timezones

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints

# A business code, such as a branch code: letters, digits, and . _ -, stored in upper case.
Code = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        min_length=1,
        max_length=20,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    ),
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
RegistrationNumber = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9 ()-]{5,30}$")]
type Website = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=200, pattern=r"^(https?://)?[^\s/@]+\.[^\s@]+$"
    ),
]
CountryCode = Annotated[str, StringConstraints(to_upper=True, pattern=r"^[A-Za-z]{2}$")]
CurrencyCode = Annotated[str, StringConstraints(to_upper=True, pattern=r"^[A-Za-z]{3}$")]


@cache
def _timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def _check_timezone(value: str) -> str:
    if value not in _timezones():
        msg = "Not an IANA time zone"
        raise ValueError(msg)
    return value


# An IANA time zone name such as Africa/Cairo (Rule §18: stored times are UTC).
Timezone = Annotated[str, AfterValidator(_check_timezone)]


def clock(value: time) -> str:
    """A time of day as the API writes it: `HH:MM`."""
    return value.strftime("%H:%M")


def _as_clock(value: object) -> object:
    return clock(value) if isinstance(value, time) else value


# A time of day, `HH:MM`, where its record says it is (API_CONVENTIONS §3).
type ClockTime = Annotated[
    str, StringConstraints(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$"), Field(examples=["08:30"])
]
# The same in a response, which reads it from its record's `time`.
ClockTimeRead = Annotated[ClockTime, BeforeValidator(_as_clock)]

# A date to plan with. The bounds leave room to count days from it, in any time zone.
Day = Annotated[date, Field(ge=date(1900, 1, 1), le=date(2199, 12, 31))]


def _plain(value: object) -> object:
    """Without spaces and dashes, and with the digits of any keyboard as 0-9."""
    if not isinstance(value, str):
        return value
    digits = (str(unicodedata.digit(char, char)) for char in value)
    return "".join(digits).replace(" ", "").replace("-", "")


# A number from a paper, such as a national ID or an IBAN. The field adds its own pattern.
PlainNumber = Annotated[str, BeforeValidator(_plain), StringConstraints(to_upper=True)]
