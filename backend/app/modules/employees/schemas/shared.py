"""Fields that several of the module's schemas share (D-101)."""

from typing import Annotated

from pydantic import Field

from app.modules.employees.models.reminders import REMIND_DAYS_RANGE
from app.shared.schemas.files import PaperIds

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
