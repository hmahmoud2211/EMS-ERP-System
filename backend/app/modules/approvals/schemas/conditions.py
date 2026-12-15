"""The step-condition language (ARCHITECTURE §10, D-089): data, never code.

A condition is a comparison of one fact with a constant, or `all`, `any`, or `not` of conditions:

    {"all": [
        {"field": "amount", "op": "gte", "value": "50000", "currency": "EGP"},
        {"not": {"field": "requester_department_id", "op": "in", "value": ["0193…"]}}
    ]}

Decimals and ids are strings. Which facts and operators fit is checked against the workflow's
entity type (`services/conditions.py`).
"""

from enum import StrEnum
from typing import Annotated, Any, Final

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from app.shared.services.approvables import FACT_NAME_PATTERN

MAX_BRANCHES: Final = 10
MAX_LIST_VALUES: Final = 50
MAX_TEXT_LENGTH: Final = 100


class ConditionOperator(StrEnum):
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    IN = "in"
    NOT_IN = "not_in"


_STRICT = ConfigDict(extra="forbid", populate_by_name=True)
type Text = Annotated[str, Field(max_length=MAX_TEXT_LENGTH)]
type TextList = Annotated[list[Text], Field(min_length=1, max_length=MAX_LIST_VALUES)]


class Comparison(BaseModel):
    model_config = _STRICT

    field: str = Field(pattern=FACT_NAME_PATTERN, examples=["amount"])
    op: ConditionOperator
    value: bool | Text | TextList = Field(examples=["50000"])
    # The currency of an `amount` comparison, and only of one.
    currency: str | None = Field(default=None, pattern="^[A-Z]{3}$", examples=["EGP"])


class AllOf(BaseModel):
    model_config = _STRICT

    all_of: list[Condition] = Field(alias="all", min_length=1, max_length=MAX_BRANCHES)


class AnyOf(BaseModel):
    model_config = _STRICT

    any_of: list[Condition] = Field(alias="any", min_length=1, max_length=MAX_BRANCHES)


class NotOf(BaseModel):
    model_config = _STRICT

    negated: Condition = Field(alias="not")


type Condition = Comparison | AllOf | AnyOf | NotOf

for _model in (AllOf, AnyOf, NotOf):
    _model.model_rebuild()

_CONDITION: TypeAdapter[Condition] = TypeAdapter(Condition)


def stored(condition: Condition) -> dict[str, Any]:
    """The condition as JSON data, as it is stored and evaluated."""
    data: dict[str, Any] = _CONDITION.dump_python(
        condition, mode="json", by_alias=True, exclude_none=True
    )
    return data
