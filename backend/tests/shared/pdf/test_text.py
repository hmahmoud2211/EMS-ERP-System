"""Numbers, amounts, days, and names as a document shows them (D-127)."""

from datetime import date
from decimal import Decimal

import pytest

from app.shared.services.pdf.text import (
    amount,
    day,
    in_language,
    isolated,
    natural,
    percent,
    plain,
)

FIRST_STRONG = chr(0x2068)
POP = chr(0x2069)


def test_numbers_are_grouped_without_trailing_zeros() -> None:
    assert plain(Decimal("1250.0000")) == isolated("1,250")
    assert plain(Decimal("2.5000")) == isolated("2.5")
    assert plain(Decimal("1E+3")) == isolated("1,000")


def test_amounts_have_the_currency_places_and_keep_their_sign_inside() -> None:
    assert amount(Decimal("-1000.5"), 2) == isolated("-1,000.50")
    assert amount(Decimal("7"), 3) == isolated("7.000")
    assert isolated("x") == f"{chr(0x2066)}x{chr(0x2069)}"


def test_a_percent_keeps_its_sign_inside() -> None:
    assert percent(Decimal("14.00")) == isolated("14%")
    assert percent(Decimal("2.50")) == isolated("2.5%")


def test_what_a_user_wrote_reads_in_its_own_direction_line_by_line() -> None:
    assert natural("12 Synthetic St.") == f"{FIRST_STRONG}12 Synthetic St.{POP}"
    assert natural("40% now\n\n60% later") == (
        f"{FIRST_STRONG}40% now{POP}\n\n{FIRST_STRONG}60% later{POP}"
    )


@pytest.mark.parametrize(
    ("locale", "shown"), [("en", "18 December 2026"), ("ar", "18 ديسمبر 2026")]
)
def test_a_day_names_its_month(locale: str, shown: str) -> None:
    assert day(date(2026, 12, 18), locale) == shown


def test_a_name_falls_back_to_the_other_language() -> None:
    assert in_language("Synthetic", "تجريبي", "ar") == "تجريبي"
    assert in_language("Synthetic", "تجريبي", "en") == "Synthetic"
    assert in_language("Synthetic", None, "ar") == "Synthetic"
    assert in_language(None, None, "en") == ""
