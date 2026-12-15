"""Numbered document types and the shape of their numbers (D-088)."""

import re
from datetime import date

import pytest

from app.shared.services.numbering import (
    NO_PERIOD,
    PREFIX_PATTERN,
    DocumentType,
    NumberFormat,
    NumberingRegistry,
    NumberingRegistryError,
    ResetPolicy,
    fiscal_year_start,
    period_of,
    render,
)

YEARLY = NumberFormat("REQ-{YYYY}-", 5, ResetPolicy.YEARLY)


def test_a_number_is_the_prefix_with_its_dates_then_the_padded_counter() -> None:
    on = date(2026, 3, 9)
    assert render(YEARLY, 42, on, 1) == "REQ-2026-00042"
    every_token = NumberFormat("{YY}{MM}/{FY}-", 3, ResetPolicy.FISCAL_YEAR)
    assert render(every_token, 7, on, 7) == "2603/2025-007"


def test_a_counter_wider_than_its_padding_keeps_every_digit() -> None:
    assert render(NumberFormat("", 2, ResetPolicy.NEVER), 1234, date(2026, 1, 1), 1) == "1234"


@pytest.mark.parametrize(
    ("on", "start_month", "expected"),
    [
        (date(2026, 1, 1), 1, 2026),
        (date(2026, 12, 31), 1, 2026),
        (date(2026, 6, 30), 7, 2025),
        (date(2026, 7, 1), 7, 2026),
    ],
)
def test_the_fiscal_year_is_named_by_the_year_it_starts_in(
    on: date, start_month: int, expected: int
) -> None:
    assert fiscal_year_start(on, start_month) == expected


def test_each_reset_policy_counts_in_its_own_period() -> None:
    on = date(2026, 6, 30)
    assert period_of(ResetPolicy.NEVER, on, 7) == NO_PERIOD
    assert period_of(ResetPolicy.YEARLY, on, 7) == "2026"
    assert period_of(ResetPolicy.FISCAL_YEAR, on, 7) == "FY2025"


@pytest.mark.parametrize(
    "number_format",
    [
        NumberFormat("REQ-", 5, ResetPolicy.YEARLY),
        NumberFormat("REQ-{YYYY}-", 5, ResetPolicy.FISCAL_YEAR),
        NumberFormat("REQ {YYYY}", 5, ResetPolicy.YEARLY),
        NumberFormat("طلب-{YYYY}", 5, ResetPolicy.YEARLY),
        NumberFormat("{YEAR}-", 5, ResetPolicy.NEVER),
        NumberFormat("R" * 31, 5, ResetPolicy.NEVER),
        NumberFormat("REQ-", 0, ResetPolicy.NEVER),
        NumberFormat("REQ-", 13, ResetPolicy.NEVER),
    ],
    ids=[
        "yearly-without-year",
        "fiscal-without-fy",
        "space",
        "arabic",
        "unknown-token",
        "too-long",
        "no-padding",
        "padding-too-wide",
    ],
)
def test_an_invalid_format_is_refused(number_format: NumberFormat) -> None:
    assert not number_format.is_valid()


@pytest.mark.parametrize(
    "number_format",
    [
        YEARLY,
        NumberFormat("INV/{YY}/", 6, ResetPolicy.YEARLY),
        NumberFormat("JE-FY{FY}-", 6, ResetPolicy.FISCAL_YEAR),
        NumberFormat("", 1, ResetPolicy.NEVER),
        NumberFormat("A.B_C-{MM}", 12, ResetPolicy.NEVER),
    ],
)
def test_a_valid_format_is_accepted(number_format: NumberFormat) -> None:
    assert number_format.is_valid()
    assert re.fullmatch(PREFIX_PATTERN, number_format.prefix)


def test_a_number_names_its_series_exactly_where_there_are_some() -> None:
    by_journal = NumberFormat("{SERIES}-{FY}-", 5, ResetPolicy.FISCAL_YEAR)
    assert render(by_journal, 7, date(2026, 6, 30), 7, "GEN") == "GEN-2025-00007"
    assert by_journal.is_valid(by_series=True)
    assert not by_journal.is_valid()
    assert not YEARLY.is_valid(by_series=True)
    assert YEARLY.missing_tokens(by_series=True) == ("{SERIES}",)
    assert by_journal.missing_tokens(by_series=True) == ()
    without_year = NumberFormat("{SERIES}-", 5, ResetPolicy.YEARLY)
    assert without_year.missing_tokens(by_series=True) == ("{YYYY}", "{YY}")


def test_the_registry_keeps_each_module_in_its_namespace() -> None:
    registry = NumberingRegistry()
    request = DocumentType("approvals.request", YEARLY)
    registry.add("approvals", request)
    assert registry.types == {"approvals.request": request}
    assert request.module_id == "approvals"

    with pytest.raises(NumberingRegistryError, match="already registered"):
        registry.add("approvals", request)
    with pytest.raises(NumberingRegistryError, match="outside module"):
        registry.add("finance", DocumentType("approvals.other", YEARLY))
    with pytest.raises(NumberingRegistryError, match="outside module"):
        registry.add("finance", DocumentType("finance.Invoice", YEARLY))
    no_year = NumberFormat("INV-", 6, ResetPolicy.YEARLY)
    with pytest.raises(NumberingRegistryError, match="invalid default"):
        registry.add("finance", DocumentType("finance.invoice", no_year))
    with pytest.raises(NumberingRegistryError, match="invalid default"):
        registry.add("finance", DocumentType("finance.entry", YEARLY, by_series=True))
