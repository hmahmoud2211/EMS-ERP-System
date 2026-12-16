"""Fields that several of the module's schemas share (D-101)."""

import unicodedata
from typing import Annotated

from pydantic import BeforeValidator, Field, StringConstraints

from app.modules.employees.models.reminders import REMIND_DAYS_RANGE
from app.shared.schemas.files import PaperIds


def _plain(value: object) -> object:
    """Without spaces and dashes, and with the digits of any keyboard as 0-9."""
    if not isinstance(value, str):
        return value
    digits = (str(unicodedata.digit(char, char)) for char in value)
    return "".join(digits).replace(" ", "").replace("-", "")


# A number from a paper, such as a national ID or an IBAN. The field adds its own pattern.
PlainNumber = Annotated[str, BeforeValidator(_plain), StringConstraints(to_upper=True)]


Papers = Annotated[
    PaperIds,
    Field(
        description="Every file it has: the caller's uploads for `employees.paper`, and those it"
        " already has that stay. It gives up the others",
    ),
]
RemindDays = Annotated[
    int,
    Field(
        ge=REMIND_DAYS_RANGE[0],
        le=REMIND_DAYS_RANGE[1],
        description="How many days before it ends a reminder goes out",
    ),
]
