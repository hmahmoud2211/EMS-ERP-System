"""Money on the wire: a plain decimal string and its currency (API_CONVENTIONS §10)."""

from decimal import Decimal
from typing import Annotated, Any

import pytest
from pydantic import Field, ValidationError

from app.shared.schemas.base import RequestSchema
from app.shared.schemas.money import DecimalText, Money, money


class Priced(RequestSchema):
    price: Annotated[DecimalText, Field(ge=0, max_digits=6, decimal_places=2)]


@pytest.mark.parametrize(
    ("amount", "wire"),
    [
        (Decimal("1250.5000"), "1250.5000"),
        (Decimal("5E+4"), "50000"),
        (Decimal("-0.0001"), "-0.0001"),
        (Decimal("1E-7"), "0.0000001"),
    ],
)
def test_amounts_are_plain_decimal_strings(amount: Decimal, wire: str) -> None:
    sent = Money(amount=amount, currency="EGP").model_dump(mode="json")
    assert sent == {"amount": wire, "currency": "EGP"}


def test_an_amount_needs_its_currency() -> None:
    assert money(None, None) is None
    assert money(Decimal(1), None) is None
    assert money(Decimal(1), "USD") == Money(amount=Decimal(1), currency="USD")


def test_the_schema_says_the_amount_is_a_string() -> None:
    schema = Money.model_json_schema(mode="serialization")
    assert schema["properties"]["amount"]["type"] == "string"


def test_a_request_sends_a_decimal_as_a_plain_string() -> None:
    assert Priced(price="1250.50").price == Decimal("1250.50")  # type: ignore[arg-type]
    assert Priced(price=Decimal("0.1")).price == Decimal("0.1")


@pytest.mark.parametrize(
    "value",
    [1250.5, 1250, True, None, "", "1e3", "1,250", " 5", "5.", ".5", "+5", "\u0665", "NaN", "5\n"],
)
def test_a_number_that_went_through_a_float_is_refused(value: Any) -> None:
    """And so is everything that isn't written out (ACCOUNTING_RULES I-3)."""
    with pytest.raises(ValidationError) as refused:
        Priced(price=value)
    assert [error["type"] for error in refused.value.errors()] == ["decimal_text"]


@pytest.mark.parametrize("value", ["-1", "1.001", "12345.67"])
def test_the_bounds_still_apply(value: str) -> None:
    with pytest.raises(ValidationError):
        Priced(price=value)  # type: ignore[arg-type]


def test_the_schema_says_a_decimal_in_a_request_is_a_string() -> None:
    price = Priced.model_json_schema()["properties"]["price"]
    assert price["type"] == "string"
    assert price["pattern"] == r"^-?[0-9]+(\.[0-9]+)?$"
