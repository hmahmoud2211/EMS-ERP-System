"""Reusable request field types (app/shared/schemas/fields.py)."""

from datetime import date, time

import pytest
from pydantic import TypeAdapter, ValidationError

from app.shared.schemas.fields import (
    ClockTime,
    ClockTimeRead,
    Code,
    CountryCode,
    Day,
    Email,
    Phone,
    Timezone,
)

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


def test_a_time_of_day_is_hours_and_minutes() -> None:
    sent: TypeAdapter[str] = TypeAdapter(ClockTime)
    assert sent.validate_python("08:30") == "08:30"
    for raw in ("24:00", "8:30", "08:60", "08:30:00", 830, None, time(8, 30)):
        with pytest.raises(ValidationError):
            sent.validate_python(raw)


def test_a_response_reads_a_time_of_day_from_its_record() -> None:
    read: TypeAdapter[str] = TypeAdapter(ClockTimeRead)
    assert read.validate_python(time(0, 5)) == "00:05"
    assert read.json_schema(mode="serialization") == TypeAdapter(ClockTime).json_schema()


def test_a_day_to_plan_with_leaves_room_to_count() -> None:
    adapter = TypeAdapter(Day)
    for raw in ("1900-01-01", "2199-12-31"):
        assert adapter.validate_python(raw) == date.fromisoformat(raw)
    for raw in ("1899-12-31", "2200-01-01", "2027-02-29", "today"):
        with pytest.raises(ValidationError):
            adapter.validate_python(raw)
