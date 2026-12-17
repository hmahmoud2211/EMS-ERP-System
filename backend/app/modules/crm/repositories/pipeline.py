"""Queries over the pipeline. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.crm.models import Opportunity
from app.shared.services.query import ListQuery, apply_filters


@dataclass(frozen=True)
class SumInStage:
    """Of the opportunities in a stage with values in one currency, or with none."""

    stage_id: uuid.UUID
    currency: str | None
    count: int
    value: Decimal | None
    weighted: Decimal | None


async def sums_by_stage(
    session: AsyncSession, visible: Select[Opportunity], query: ListQuery
) -> Sequence[SumInStage]:
    """Over what the filters leave of the opportunities that the caller sees."""
    value = Opportunity.estimated_value
    statement = (
        apply_filters(visible, query)
        .with_only_columns(
            Opportunity.stage_id,
            Opportunity.currency_code,
            func.count(),
            func.sum(value),
            func.sum(value * Opportunity.probability / 100),
        )
        .group_by(Opportunity.stage_id, Opportunity.currency_code)
        .order_by(Opportunity.currency_code)
    )
    return [SumInStage(*row) for row in (await session.execute(statement)).all()]
