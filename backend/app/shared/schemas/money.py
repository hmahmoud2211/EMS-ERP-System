"""Money on the wire (API_CONVENTIONS §10): a decimal string and its ISO 4217 code, together.

    {"amount": "1250.5000", "currency": "EGP"}

The string is plain: no exponent and no thousands separators. It keeps the stored scale; rounding
to the currency's minor units happens in the service that computes the amount (ACCOUNTING_RULES).
"""

from decimal import Decimal
from typing import Annotated

from pydantic import Field, PlainSerializer

from app.shared.schemas.base import ResponseSchema

# A decimal sent as a plain string. Pydantic's own string form may use an exponent ("5E+4").
PlainDecimal = Annotated[
    Decimal, PlainSerializer(lambda value: format(value, "f"), return_type=str, when_used="json")
]


class Money(ResponseSchema):
    amount: PlainDecimal = Field(examples=["1250.5000"])
    currency: str = Field(pattern="^[A-Z]{3}$", examples=["EGP"])


def money(amount: Decimal | None, currency: str | None) -> Money | None:
    """The amount with its currency, or None when there is no amount."""
    if amount is None or currency is None:
        return None
    return Money(amount=amount, currency=currency)
