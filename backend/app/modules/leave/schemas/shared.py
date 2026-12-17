"""Fields that several of the module's schemas share (D-107)."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field, PlainSerializer, StringConstraints

from app.modules.leave.models.requests import REASON_MAX_LENGTH
from app.modules.leave.models.types import DAYS_RANGE
from app.shared.schemas.money import DecimalText

type Reason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REASON_MAX_LENGTH)
]
# A number of days in a request, such as "1.75".
DaysText = Annotated[
    DecimalText, Field(ge=DAYS_RANGE[0], le=DAYS_RANGE[1], decimal_places=2, examples=["21"])
]
# The same in a response, always to the hundredth.
Days = Annotated[
    Decimal,
    PlainSerializer(lambda days: format(days, ".2f"), return_type=str, when_used="json"),
]
