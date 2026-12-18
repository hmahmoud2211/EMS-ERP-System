"""What the customer reads in a quotation, as the text of its PDF (D-127).

It is made from what the revision offers, and from nothing it costs: no field of the document can
hold a cost or a margin (D-126). Amounts are to the currency's minor units, numbers are isolated
for Arabic text, and every label is in the document's language.
"""

import uuid
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from app.core.i18n import translate
from app.modules.crm.interface import Addressee
from app.modules.sales.models import QuotationLine, QuotationRevision, QuotationSection
from app.shared.services.pdf.frame import DEFAULT_COLOR, Frame, Party
from app.shared.services.pdf.text import amount, day, isolated, natural, percent, plain


@dataclass(frozen=True)
class Figure:
    label: str
    value: str
    total: bool = False


@dataclass(frozen=True)
class Row:
    number: str
    description: str
    unit: str
    quantity: str
    unit_price: str
    amount: str


@dataclass(frozen=True)
class Part:
    """A section of the bill of quantities."""

    number: str
    title: str
    rows: tuple[Row, ...]
    subtotal: str


@dataclass(frozen=True)
class QuotationDocument:
    frame: Frame
    draft: bool
    facts: tuple[Figure, ...]
    customer: Party
    attention: str | None
    subject: str
    parts: tuple[Part, ...]
    totals: tuple[Figure, ...]
    terms: tuple[Figure, ...]


@dataclass(frozen=True)
class Offer:
    """Everything the document is made from."""

    number: str
    revision: QuotationRevision
    sections: Sequence[QuotationSection]
    lines: Sequence[QuotationLine]
    minor_units: int
    issuer: Party
    addressee: Addressee
    issued_on: date
    color: str | None = None
    # A `data:` URI.
    logo: str | None = None


class _Labels:
    def __init__(self, locale: str) -> None:
        self.locale = locale

    def __call__(self, key: str, /, **params: Any) -> str:
        return translate(f"pdfs.sales.quotation.{key}", self.locale, params)


def quotation_document(offer: Offer, locale: str) -> QuotationDocument:
    """A revision that isn't approved yet is a draft, and says so on every page."""
    label, revision = _Labels(locale), offer.revision
    draft = revision.approved_at is None
    frame = Frame(
        title=label("title"),
        reference=label(
            "reference", number=isolated(offer.number), revision=isolated(f"{revision.revision_no}")
        ),
        issuer=offer.issuer,
        color=offer.color or DEFAULT_COLOR,
        logo=offer.logo,
        watermark=label("draft") if draft else None,
    )
    attention = offer.addressee.attention
    return QuotationDocument(
        frame=frame,
        draft=draft,
        facts=_facts(offer, label),
        customer=offer.addressee.party,
        attention=label("attention", name=natural(attention)) if attention else None,
        subject=revision.title,
        parts=_parts(offer),
        totals=_totals(revision, offer.minor_units, label),
        terms=tuple(
            Figure(label(name), text)
            for name, text in (
                ("payment_terms", revision.payment_terms),
                ("delivery_terms", revision.delivery_terms),
                ("notes", revision.notes),
            )
            if text and text.strip()
        ),
    )


def _facts(offer: Offer, label: _Labels) -> tuple[Figure, ...]:
    revision = offer.revision
    facts = [
        Figure(label("number"), isolated(offer.number)),
        Figure(label("revision"), isolated(f"{revision.revision_no}")),
        Figure(label("date"), day(offer.issued_on, label.locale)),
    ]
    if revision.valid_until is not None:
        facts.append(Figure(label("valid_until"), day(revision.valid_until, label.locale)))
    facts.append(Figure(label("currency"), isolated(revision.currency_code)))
    return tuple(facts)


def _parts(offer: Offer) -> tuple[Part, ...]:
    """Numbered as the customer reads them: 1, then 1.1, 1.2."""
    places = offer.minor_units
    by_section: dict[uuid.UUID, list[QuotationLine]] = defaultdict(list)
    for line in offer.lines:
        by_section[line.section_id].append(line)
    parts = []
    for count, section in enumerate(offer.sections, start=1):
        lines = by_section[section.id]
        rows = tuple(
            Row(
                number=isolated(f"{count}.{position}"),
                description=line.description,
                unit=line.unit,
                quantity=plain(line.quantity),
                unit_price=amount(line.unit_price, places),
                amount=amount(line.amount, places),
            )
            for position, line in enumerate(lines, start=1)
        )
        subtotal = sum((line.amount for line in lines), Decimal(0))
        parts.append(Part(isolated(f"{count}"), section.title, rows, amount(subtotal, places)))
    return tuple(parts)


def _totals(revision: QuotationRevision, places: int, label: _Labels) -> tuple[Figure, ...]:
    totals = [Figure(label("subtotal"), amount(revision.subtotal, places))]
    if revision.discount_total:
        named = (
            label("discount_percent", percent=percent(revision.discount_percent))
            if revision.discount_percent is not None
            else label("discount")
        )
        totals.append(Figure(named, amount(-revision.discount_total, places)))
    if revision.tax_percent is not None:
        totals.append(
            Figure(
                label("tax", percent=percent(revision.tax_percent)),
                amount(revision.tax_total, places),
            )
        )
    currency = isolated(revision.currency_code)
    totals.append(
        Figure(label("total", currency=currency), amount(revision.total, places), total=True)
    )
    return tuple(totals)
