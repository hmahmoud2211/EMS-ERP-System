"""A quotation's revisions (D-126): the current one, what it comes to, and the next one.

Every change to a revision or to its bill of quantities is counted again here, and moves the
quotation's version on, so that whoever sends it for approval has read the latest of it.
"""

import uuid
from collections.abc import Collection, Sequence
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sales.enums import EDITABLE, RevisionStatus
from app.modules.sales.exceptions import SalesError, sales_error
from app.modules.sales.models import Quotation, QuotationLine, QuotationRevision, QuotationSection
from app.modules.sales.services.totals import Terms, Totals, line_figures, totals
from app.shared.repositories.records import RecordRepository
from app.shared.repositories.reference import get_currency

# What a revision copies into the next one: its terms. Its dates and figures start again.
_TERMS: Final = (
    "title",
    "contact_id",
    "currency_code",
    "valid_until",
    "discount_percent",
    "discount_amount",
    "tax_percent",
    "payment_terms",
    "delivery_terms",
    "notes",
)
_SECTION: Final = ("position", "title")
_LINE: Final = (
    "position",
    "kind",
    "product_id",
    "description",
    "unit",
    "quantity",
    "unit_price",
    "unit_cost",
    "amount",
    "cost_amount",
)


class Revisions:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.revisions = RecordRepository(session, QuotationRevision, organization_id)
        self.sections = RecordRepository(session, QuotationSection, organization_id)
        self.lines = RecordRepository(session, QuotationLine, organization_id)

    async def numbered(self, quotation: Quotation, revision_no: int) -> QuotationRevision | None:
        return await self.revisions.one(
            QuotationRevision.quotation_id == quotation.id,
            QuotationRevision.revision_no == revision_no,
        )

    async def current(self, quotation: Quotation) -> QuotationRevision:
        revision = await self.numbered(quotation, quotation.revision_no)
        if revision is None:
            msg = "A quotation lost its current revision"
            raise LookupError(msg)
        return revision

    async def currents(
        self, quotations: Collection[Quotation]
    ) -> dict[uuid.UUID, QuotationRevision]:
        """The current revision of each, by the quotation's id: one query for a page."""
        if not quotations:
            return {}
        pairs = [(each.id, each.revision_no) for each in quotations]
        key = tuple_(QuotationRevision.quotation_id, QuotationRevision.revision_no)
        return {each.quotation_id: each for each in await self.revisions.all(key.in_(pairs))}

    async def editable(self, quotation: Quotation) -> QuotationRevision:
        revision = await self.current(quotation)
        if revision.status not in EDITABLE:
            raise sales_error(SalesError.REVISION_LOCKED)
        return revision

    async def bill(
        self, revision_id: uuid.UUID
    ) -> tuple[Sequence[QuotationSection], Sequence[QuotationLine]]:
        """In the order the customer reads them."""
        sections = await self.sections.all(
            QuotationSection.revision_id == revision_id,
            order_by=(QuotationSection.position, QuotationSection.id),
        )
        lines = await self.lines.all(
            QuotationLine.revision_id == revision_id,
            order_by=(QuotationLine.position, QuotationLine.id),
        )
        return sections, lines

    async def recount(self, quotation: Quotation, revision: QuotationRevision) -> Totals:
        """Every line again, as the currency may have changed, then the totals."""
        currency = await get_currency(self.session, revision.currency_code)
        if currency is None:
            msg = f"Unknown currency {revision.currency_code!r}"
            raise LookupError(msg)
        lines = await self.lines.all(QuotationLine.revision_id == revision.id)
        figures = []
        for line in lines:
            figure = line_figures(
                line.quantity, line.unit_price, line.unit_cost, currency.minor_units
            )
            if (line.amount, line.cost_amount) != (figure.amount, figure.cost_amount):
                line.amount, line.cost_amount = figure.amount, figure.cost_amount
            figures.append(figure)
        terms = Terms(revision.discount_percent, revision.discount_amount, revision.tax_percent)
        result = totals(figures, terms, currency.minor_units)
        if result.discount_exceeds:
            raise sales_error(SalesError.DISCOUNT_EXCEEDS)
        revision.subtotal = result.subtotal
        revision.discount_total = result.discount_total
        revision.tax_total = result.tax_total
        revision.total = result.total
        revision.cost_total = result.cost_total
        follow(quotation, revision)
        return result

    async def following(
        self, quotation: Quotation, revision: QuotationRevision
    ) -> QuotationRevision:
        """The next revision, a draft with the same terms and bill of quantities."""
        new = QuotationRevision(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            quotation_id=quotation.id,
            revision_no=revision.revision_no + 1,
            status=RevisionStatus.DRAFT,
            **{name: getattr(revision, name) for name in _TERMS},
        )
        self.session.add(new)
        await self.session.flush()
        sections, lines = await self.bill(revision.id)
        copies: dict[uuid.UUID, uuid.UUID] = {}
        for section in sections:
            copies[section.id] = uuid.uuid7()
            values = {name: getattr(section, name) for name in _SECTION}
            self.session.add(self._section(copies[section.id], new.id, values))
        await self.session.flush()
        for line in lines:
            values = {name: getattr(line, name) for name in _LINE}
            self.session.add(self._line(new.id, copies[line.section_id], values))
        await self.session.flush()
        quotation.revision_no = new.revision_no
        await self.recount(quotation, new)
        return new

    def _section(
        self, section_id: uuid.UUID, revision_id: uuid.UUID, values: dict[str, object]
    ) -> QuotationSection:
        return QuotationSection(
            id=section_id, organization_id=self.organization_id, revision_id=revision_id, **values
        )

    def _line(
        self, revision_id: uuid.UUID, section_id: uuid.UUID, values: dict[str, object]
    ) -> QuotationLine:
        return QuotationLine(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            revision_id=revision_id,
            section_id=section_id,
            **values,
        )


def stored(revision: QuotationRevision, uncosted: int = 0) -> Totals:
    """What the revision came to when it was last counted."""
    return Totals(
        subtotal=revision.subtotal,
        discount_total=revision.discount_total,
        tax_total=revision.tax_total,
        total=revision.total,
        cost_total=revision.cost_total,
        uncosted=uncosted,
    )


def follow(quotation: Quotation, revision: QuotationRevision) -> None:
    """The quotation shows its current revision, and moves its version on."""
    quotation.title = revision.title
    quotation.status = revision.status
    quotation.updated_at = datetime.now(UTC)
