"""Document sequences: `/document-sequences` (D-088)."""

from typing import Annotated, Final

from pydantic import Field, StringConstraints

from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Code
from app.shared.services.numbering import (
    PADDING_RANGE,
    PREFIX_MAX_LENGTH,
    PREFIX_PATTERN,
    SERIES_MAX_LENGTH,
    ResetPolicy,
)

# Twelve digits: the widest padding.
MAX_NUMBER: Final = 999_999_999_999

Prefix = Annotated[
    str,
    StringConstraints(max_length=PREFIX_MAX_LENGTH, pattern=PREFIX_PATTERN),
    Field(
        description="Letters, digits, `-`, `/`, `_`, `.`, and the tokens `{YYYY}`, `{YY}`, `{MM}`,"
        " `{FY}`, `{SERIES}`. A counter that restarts needs its period in the prefix, and a type"
        " with series its `{SERIES}`.",
        examples=["REQ-{YYYY}-"],
    ),
]


class SeriesNumber(ResponseSchema):
    """A series that has issued numbers in the current period, such as a journal."""

    series: str = Field(examples=["GEN"])
    next_number: int
    preview: str


class DocumentSequenceRead(ResponseSchema):
    document_type: str = Field(examples=["approvals.request"])
    module_id: str
    gapless: bool = Field(
        description="Legally numbered: no number may be skipped, and documents are never deleted"
    )
    by_series: bool = Field(
        description="Each series, such as a journal, has a counter of its own, listed in `series`"
    )
    customized: bool = Field(description="False while the type's default format applies")
    prefix: str
    padding: int
    reset_policy: ResetPolicy
    period: str = Field(
        description="The counter in use today: `all`, a year such as `2026`, or `FY2026`"
    )
    next_number: int | None = Field(
        description="The counter's next value in that period; null for a type with series"
    )
    preview: str = Field(
        description="The next number, as it would be issued today; with series, the first of a new"
        " one, whose code stands for `{SERIES}`"
    )
    series: list[SeriesNumber]


class DocumentSequenceUpdate(RequestSchema):
    """Replaces the organization's format. The reset policy can't change once numbers are issued."""

    prefix: Prefix
    padding: int = Field(ge=PADDING_RANGE[0], le=PADDING_RANGE[1], examples=[5])
    reset_policy: ResetPolicy


class NextNumber(RequestSchema):
    """For continuing a series begun elsewhere, or for skipping ahead where gaps are allowed."""

    next_number: int = Field(ge=1, le=MAX_NUMBER, examples=[1500])
    series: Annotated[Code, Field(max_length=SERIES_MAX_LENGTH)] | None = Field(
        default=None, description="Whose counter: required for a type with series, else refused"
    )
