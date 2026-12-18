"""A quotation's PDF (D-127)."""

from typing import Literal

from pydantic import Field

from app.shared.schemas.base import RequestSchema


class QuotationPdfCreate(RequestSchema):
    language: Literal["en", "ar"] | None = Field(
        default=None,
        description="The customer's language. Left out, the request's (`Accept-Language`).",
    )
