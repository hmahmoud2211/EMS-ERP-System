"""Reusable request field types (app/shared/schemas/fields.py)."""

import pytest
from pydantic import TypeAdapter, ValidationError

from app.shared.schemas.fields import Code, CountryCode, Email, Phone, Timezone

CODE = TypeAdapter(Code)


@pytest.mark.parametrize(
    ("raw", "stored"), [(" hq ", "HQ"), ("cai-01", "CAI-01"), ("a.b_c", "A.B_C")]
)
def test_codes_are_trimmed_and_upper_cased(raw: str, stored: str) -> None:
    assert CODE.validate_python(raw) == stored


@pytest.mark.parametrize("raw", ["", "-HQ", "H Q", "x" * 21, "فرع"])
def test_invalid_codes_are_rejected(raw: str) -> None:
    with pytest.raises(ValidationError):
        CODE.validate_python(raw)


def test_time_zones_must_be_iana_names() -> None:
    adapter = TypeAdapter(Timezone)
    assert adapter.validate_python("Africa/Cairo") == "Africa/Cairo"
    with pytest.raises(ValidationError):
        adapter.validate_python("Cairo")


def test_contact_fields_have_a_plausible_shape() -> None:
    assert (
        TypeAdapter(Email).validate_python(" synthetic@example.test ") == "synthetic@example.test"
    )
    assert TypeAdapter(Phone).validate_python("+20 (2) 1234-5678") == "+20 (2) 1234-5678"
    assert TypeAdapter(CountryCode).validate_python("eg") == "EG"
    for adapter, raw in ((TypeAdapter(Email), "not-an-email"), (TypeAdapter(Phone), "call me")):
        with pytest.raises(ValidationError):
            adapter.validate_python(raw)
