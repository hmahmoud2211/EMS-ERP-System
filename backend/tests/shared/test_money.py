"""Money on the wire: a plain decimal string and its currency (API_CONVENTIONS §10)."""

from decimal import Decimal

import pytest

from app.shared.schemas.money import Money, money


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
