"""A quotation's PDF (D-127)."""

from typing import Literal

from pydantic import Field

from app.shared.schemas.base import RequestSchema


class QuotationPdfCreate(RequestSchema):
    language: Literal["en", "ar"] = Field(description="The language the customer reads")
