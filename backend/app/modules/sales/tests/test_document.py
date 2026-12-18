"""What the customer reads in a quotation's PDF (D-127): what is offered, never what it costs.

The document is built and laid out without a database: every value here is synthetic.
"""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Final

import pytest

from app.modules.crm.interface import Addressee
from app.modules.sales.models import QuotationLine, QuotationRevision, QuotationSection
from app.modules.sales.services.document import Figure, Offer, quotation_document
from app.modules.sales.services.pdfs import html_of
from app.shared.services.pdf.frame import Party
from app.shared.services.pdf.text import isolated

APPROVED: Final = datetime(2026, 12, 18, 9, tzinfo=UTC)
# What the lines and the revision cost, in every way the document could show them.
COSTS: Final = ("4321.99", "4,321.99", "8643.98", "8,643.98", "98765.43", "98,765.43")
REVISION: Final[dict[str, Any]] = {
    "revision_no": 2,
    "title": "Synthetic BMS upgrade",
    "currency_code": "EGP",
    "valid_until": date(2027, 1, 31),
    "discount_percent": None,
    "discount_amount": None,
    "tax_percent": None,
    "subtotal": Decimal("82500.00"),
    "discount_total": Decimal(0),
    "tax_total": Decimal(0),
    "total": Decimal("82500.00"),
    "cost_total": Decimal("98765.43"),
    "payment_terms": None,
    "delivery_terms": None,
    "notes": None,
    "approved_at": APPROVED,
}


def offer(**values: Any) -> Offer:
    """Two sections, the first with two lines and the second with none, each line costed."""
    sections = [
        QuotationSection(id=uuid.uuid7(), position=1, title="Synthetic panels"),
        QuotationSection(id=uuid.uuid7(), position=3, title="Synthetic commissioning"),
    ]
    lines = [
        _line(sections[0], "Synthetic controller", "4", "18500.00"),
        _line(sections[0], "Synthetic module", "2.5", "3400.00"),
    ]
    return Offer(
        number="QUO-TEST-00042",
        revision=QuotationRevision(**(REVISION | values)),
        sections=sections,
        lines=lines,
        minor_units=2,
        issuer=Party("Synthetic Engineering Co.", ("Synthetic St., Cairo",)),
        addressee=Addressee(Party("Synthetic Water Co."), "Synthetic Person, Engineer"),
        issued_on=date(2026, 12, 18),
    )


def _line(section: QuotationSection, description: str, quantity: str, price: str) -> QuotationLine:
    return QuotationLine(
        section_id=section.id,
        description=description,
        unit="pcs",
        quantity=Decimal(quantity),
        unit_price=Decimal(price),
        amount=Decimal(quantity) * Decimal(price),
        unit_cost=Decimal("4321.99"),
        cost_amount=Decimal("8643.98"),
    )


@pytest.mark.parametrize("locale", ["en", "ar"])
def test_costs_and_margins_never_reach_the_document(locale: str) -> None:
    html = html_of(quotation_document(offer(), locale), locale)
    assert isolated("18,500.00") in html
    assert [cost for cost in COSTS if cost in html] == []


def test_lines_are_numbered_by_section_with_its_total() -> None:
    first, second = quotation_document(offer(), "en").parts
    assert (first.number, first.title, second.number) == (
        isolated("1"),
        "Synthetic panels",
        isolated("2"),
    )
    assert [(row.number, row.quantity, row.amount) for row in first.rows] == [
        (isolated("1.1"), isolated("4"), isolated("74,000.00")),
        (isolated("1.2"), isolated("2.5"), isolated("8,500.00")),
    ]
    assert (first.subtotal, second.rows, second.subtotal) == (
        isolated("82,500.00"),
        (),
        isolated("0.00"),
    )


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({}, [("Subtotal", "82,500.00"), ("Total (EGP)", "82,500.00")]),
        (
            {
                "discount_percent": Decimal("5.00"),
                "discount_total": Decimal("4125.00"),
                "tax_percent": Decimal("14.00"),
                "tax_total": Decimal("10972.50"),
            },
            [
                ("Subtotal", "82,500.00"),
                ("Discount (5%)", "-4,125.00"),
                ("Tax (14%)", "10,972.50"),
                ("Total (EGP)", "82,500.00"),
            ],
        ),
        (
            {"discount_amount": Decimal(500), "discount_total": Decimal(500)},
            [("Subtotal", "82,500.00"), ("Discount", "-500.00"), ("Total (EGP)", "82,500.00")],
        ),
    ],
)
def test_the_totals_show_the_discount_and_tax_that_apply(
    values: dict[str, Any], expected: list[tuple[str, str]]
) -> None:
    totals = quotation_document(offer(**values), "en").totals
    marks = str.maketrans("", "", chr(0x2066) + chr(0x2069))
    shown = [(each.label.translate(marks), each.value.translate(marks)) for each in totals]
    assert shown == expected
    assert [each.total for each in totals] == [False] * (len(totals) - 1) + [True]


@pytest.mark.parametrize(("locale", "mark"), [("en", "DRAFT"), ("ar", "مسودة")])
def test_a_revision_before_its_approval_says_it_is_a_draft(locale: str, mark: str) -> None:
    draft = quotation_document(offer(approved_at=None), locale)
    assert (draft.draft, draft.frame.watermark) == (True, mark)
    assert mark in html_of(draft, locale)
    approved = quotation_document(offer(), locale)
    assert (approved.draft, approved.frame.watermark) == (False, None)


def test_only_the_terms_and_days_it_has_are_shown() -> None:
    bare = quotation_document(offer(valid_until=None, notes="  "), "en")
    assert [fact.label for fact in bare.facts] == ["Quotation no.", "Revision", "Date", "Currency"]
    assert bare.terms == ()
    written = quotation_document(
        offer(payment_terms="40% with the order", notes="Synthetic notes"), "en"
    )
    assert written.terms == (
        Figure("Payment terms", "40% with the order"),
        Figure("Notes", "Synthetic notes"),
    )


def test_what_the_customer_reads_is_in_their_language_and_escaped() -> None:
    document = quotation_document(offer(title="<b>Synthetic</b>"), "ar")
    html = html_of(document, "ar")
    assert '<html lang="ar" dir="rtl">' in html
    assert "&lt;b&gt;Synthetic&lt;/b&gt;" in html
    assert "<b>Synthetic" not in html
    assert document.frame.title == "عرض سعر"
    assert document.facts[2].value == "18 ديسمبر 2026"
