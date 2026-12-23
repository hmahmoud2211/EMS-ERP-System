"""Figures over the quotations a caller sees. Repositories never commit (Rule §11)."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sales.models import Quotation, QuotationRevision
from app.shared.services.query import ListQuery, apply_filters


@dataclass(frozen=True)
class SumInStatus:
    """Of the quotations in one status whose current revision is in one currency."""

    status: str
    currency: str
    count: int
    total: Decimal


async def sums_by_status(
    session: AsyncSession, visible: Select[Quotation], query: ListQuery
) -> Sequence[SumInStatus]:
    """Over what the filters leave of the quotations that the caller sees: each one's current
    revision, with tax, as the customer is asked to pay it."""
    current = and_(
        QuotationRevision.organization_id == Quotation.organization_id,
        QuotationRevision.quotation_id == Quotation.id,
        QuotationRevision.revision_no == Quotation.revision_no,
    )
    statement = (
        apply_filters(visible, query)
        .join(QuotationRevision, current)
        .with_only_columns(
            Quotation.status,
            QuotationRevision.currency_code,
            func.count(),
            func.sum(QuotationRevision.total),
        )
        .group_by(Quotation.status, QuotationRevision.currency_code)
        .order_by(QuotationRevision.currency_code)
    )
    return [SumInStatus(*row) for row in (await session.execute(statement)).all()]
