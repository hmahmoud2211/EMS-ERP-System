"""Figures over quotations, such as Home's (D-132)."""

from pydantic import Field

from app.modules.sales.enums import RevisionStatus
from app.shared.schemas.base import ResponseSchema
from app.shared.schemas.money import Money


class StatusTotals(ResponseSchema):
    status: RevisionStatus
    count: int
    # One sum for each currency: amounts in different ones are never added up.
    values: list[Money] = Field(description="The current revisions' totals, with tax")


class QuotationSummary(ResponseSchema):
    """The statuses in their order, each with what the caller sees in it. One without any
    quotation is left out."""

    statuses: list[StatusTotals]
