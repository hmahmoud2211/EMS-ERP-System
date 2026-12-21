"""A quotation as another module's record shows it, such as a tender's commercial offer (D-129)."""

import uuid

from pydantic import Field

from app.modules.sales.enums import RevisionStatus
from app.shared.schemas.base import ResponseSchema
from app.shared.schemas.money import Money


class QuotationOffer(ResponseSchema):
    id: uuid.UUID
    number: str
    title: str
    status: RevisionStatus = Field(description="The current revision's")
    revision_no: int
    total: Money
