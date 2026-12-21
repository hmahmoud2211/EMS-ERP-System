"""Field types the module's schemas share (D-130)."""

from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.contracts.models.contracts import NOTE_MAX_LENGTH, TERMS_MAX_LENGTH
from app.shared.schemas.money import DecimalText

type Amount = Annotated[DecimalText, Field(gt=0, max_digits=19, decimal_places=4)]
type Value = Annotated[DecimalText, Field(ge=0, max_digits=19, decimal_places=4)]
# Negative takes off the value.
type Change = Annotated[DecimalText, Field(max_digits=19, decimal_places=4)]
type Percent = Annotated[DecimalText, Field(ge=0, le=100, max_digits=5, decimal_places=2)]
type ContractRemindDays = Annotated[int, Field(ge=0, le=90, description="Days before")]
type ContractNote = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTE_MAX_LENGTH)
]
type Terms = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TERMS_MAX_LENGTH)
]
