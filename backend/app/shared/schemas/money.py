"""Money on the wire (API_CONVENTIONS §10): a decimal string and its ISO 4217 code, together.

    {"amount": "1250.5000", "currency": "EGP"}

The string is plain: no exponent and no thousands separators. It keeps the stored scale; rounding
to the currency's minor units happens in the service that computes the amount (ACCOUNTING_RULES).

Requests send decimals the same way. `DecimalText` refuses a JSON number: a client that has one has
already been through a binary float (ACCOUNTING_RULES I-3).
"""

import re
from decimal import Decimal
from typing import Annotated, Any, Final

from pydantic import BeforeValidator, Field, PlainSerializer, WithJsonSchema
from pydantic_core import PydanticCustomError

from app.shared.schemas.base import ResponseSchema

# A decimal sent as a plain string. Pydantic's own string form may use an exponent ("5E+4").
PlainDecimal = Annotated[
    Decimal, PlainSerializer(lambda value: format(value, "f"), return_type=str, when_used="json")
]

_PLAIN: Final = r"^-?[0-9]+(\.[0-9]+)?$"


def _plain_text(value: Any) -> Any:
    """Passes a `Decimal`, for code that builds the schema itself."""
    if isinstance(value, Decimal) or (isinstance(value, str) and re.fullmatch(_PLAIN, value)):
        return value
    raise PydanticCustomError("decimal_text", "Send the decimal as a plain string")


# A decimal in a request, such as "1250.50". Add the bounds: `Annotated[DecimalText, Field(gt=0)]`.
DecimalText = Annotated[
    Decimal,
    BeforeValidator(_plain_text),
    WithJsonSchema({"type": "string", "pattern": _PLAIN, "examples": ["1250.50"]}),
]


class Money(ResponseSchema):
    amount: PlainDecimal = Field(examples=["1250.5000"])
    currency: str = Field(pattern="^[A-Z]{3}$", examples=["EGP"])


def money(amount: Decimal | None, currency: str | None) -> Money | None:
    """The amount with its currency, or None when there is no amount."""
    if amount is None or currency is None:
        return None
    return Money(amount=amount, currency=currency)
