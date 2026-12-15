"""Document sequences: `/document-sequences` (D-088)."""

from typing import Annotated, Final

from pydantic import Field, StringConstraints

from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.services.numbering import (
    PADDING_RANGE,
    PREFIX_MAX_LENGTH,
    PREFIX_PATTERN,
    ResetPolicy,
)

# Twelve digits: the widest padding.
MAX_NUMBER: Final = 999_999_999_999

Prefix = Annotated[
    str,
    StringConstraints(max_length=PREFIX_MAX_LENGTH, pattern=PREFIX_PATTERN),
    Field(
        description="Letters, digits, `-`, `/`, `_`, `.`, and the tokens `{YYYY}`, `{YY}`, `{MM}`,"
        " `{FY}`. A counter that restarts needs its period in the prefix.",
        examples=["REQ-{YYYY}-"],
    ),
]


class DocumentSequenceRead(ResponseSchema):
    document_type: str = Field(examples=["approvals.request"])
    module_id: str
    gapless: bool = Field(
        description="Legally numbered: no number may be skipped, and documents are never deleted"
    )
    customized: bool = Field(description="False while the type's default format applies")
    prefix: str
    padding: int
    reset_policy: ResetPolicy
    period: str = Field(
        description="The counter in use today: `all`, a year such as `2026`, or `FY2026`"
    )
    next_number: int = Field(description="The counter's next value in that period")
    preview: str = Field(description="The next number, as it would be issued today")


class DocumentSequenceUpdate(RequestSchema):
    """Replaces the organization's format. The reset policy can't change once numbers are issued."""

    prefix: Prefix
    padding: int = Field(ge=PADDING_RANGE[0], le=PADDING_RANGE[1], examples=[5])
    reset_policy: ResetPolicy


class NextNumber(RequestSchema):
    """For continuing a series begun elsewhere, or for skipping ahead where gaps are allowed."""

    next_number: int = Field(ge=1, le=MAX_NUMBER, examples=[1500])
