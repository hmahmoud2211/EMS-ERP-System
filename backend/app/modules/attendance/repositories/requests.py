"""Queries for the stays of corrections (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import CorrectionStay, Stay


class CorrectionStays:
    """What corrections ask for, and what they replaced."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def of(
        self, correction_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[CorrectionStay]]:
        """By correction, in order of time."""
        by_correction: dict[uuid.UUID, list[CorrectionStay]] = defaultdict(list)
        if not correction_ids:
            return by_correction
        statement = (
            select(CorrectionStay)
            .where(
                CorrectionStay.organization_id == self.organization_id,
                CorrectionStay.correction_id.in_(correction_ids),
            )
            .order_by(CorrectionStay.correction_id, CorrectionStay.position)
            .execution_options(populate_existing=True)
        )
        for stay in (await self.session.execute(statement)).scalars():
            by_correction[stay.correction_id].append(stay)
        return by_correction

    async def replaced_by(self, correction_id: uuid.UUID) -> Sequence[Stay]:
        statement = (
            select(Stay)
            .where(
                Stay.organization_id == self.organization_id, Stay.replaced_by_id == correction_id
            )
            .order_by(Stay.check_in_at)
        )
        return (await self.session.execute(statement)).scalars().all()
