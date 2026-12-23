"""Figures over quotations (D-132): how many are in each status, and what they come to."""

from collections.abc import Sequence

from app.modules.sales.enums import RevisionStatus
from app.modules.sales.repositories.summary import SumInStatus
from app.modules.sales.schemas.summary import QuotationSummary, StatusTotals
from app.shared.schemas.money import Money


def quotation_summary(sums: Sequence[SumInStatus]) -> QuotationSummary:
    statuses = []
    for status in RevisionStatus:
        mine = [each for each in sums if each.status == status]
        if mine:
            values = [Money(amount=each.total, currency=each.currency) for each in mine]
            count = sum(each.count for each in mine)
            statuses.append(StatusTotals(status=status, count=count, values=values))
    return QuotationSummary(statuses=statuses)
