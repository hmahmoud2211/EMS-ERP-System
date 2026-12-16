"""Usage checks that `attendance` registers for the organization's records (ARCHITECTURE §6.3).

A business location stays active while somebody is to work there, today or later. Whoever has left
doesn't keep it open.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import ScheduleAssignment, ShiftAssignment
from app.modules.employees.interface import employed_from
from app.modules.organizations.interface import usage
from app.shared.services.usage import UsageCheck


async def _somebody_works_at(
    session: AsyncSession, organization_id: uuid.UUID, location_id: uuid.UUID
) -> bool:
    today = datetime.now(UTC).date()
    conditions = [
        exists().where(
            model.organization_id == organization_id,
            model.business_location_id == location_id,
            model.ends_on.is_(None) | (model.ends_on >= today),
            employed_from(organization_id, model.employee_id, today),
        )
        for model in (ScheduleAssignment, ShiftAssignment)
    ]
    return bool((await session.execute(select(or_(*conditions)))).scalar_one())


USAGE_CHECKS: dict[str, UsageCheck] = {usage.BUSINESS_LOCATION: _somebody_works_at}
