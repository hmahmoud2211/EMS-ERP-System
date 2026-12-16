"""What the attendance setup shares (D-103): the order its changes run in, and the rule that the
shifts of a schedule never overlap."""

import uuid
from collections.abc import Mapping
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import Shift, WorkSchedule
from app.modules.attendance.models.schedules import MINUTES_IN_DAY
from app.modules.attendance.plan import ScheduledShift
from app.shared.services.catalogs import CatalogService
from app.shared.services.locks import lock_for_transaction

SETUP_LOCK: Final = "attendance.setup"


async def lock_setup(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """Changes to shifts, schedules, and who has them run one at a time in an organization, since
    their rules depend on several rows at once. Taken before any row is locked."""
    await lock_for_transaction(session, SETUP_LOCK, organization_id)


class SetupService[ModelT](CatalogService[ModelT]):
    """A list of the setup: shifts, or schedules."""

    async def _to_change(self, record_id: uuid.UUID) -> Any:
        await lock_setup(self.session, self.access.organization_id)
        return await super()._to_change(record_id)


def overlapping_days(schedule: WorkSchedule, days: Mapping[int, ScheduledShift]) -> list[int]:
    """The days whose shift begins before the one of the day before has ended. The cycle starts
    again after its last day. A shift lasts a day at most, so only neighbours can overlap."""
    overlapping = []
    for number, day in days.items():
        before = days.get(number - 1 or schedule.cycle_days)
        if before is None:
            continue
        ends = _starts_at(before.shift) + before.shift.duration_minutes - MINUTES_IN_DAY
        if ends > _starts_at(day.shift):
            overlapping.append(number)
    return overlapping


def _starts_at(shift: Shift) -> int:
    return shift.start_time.hour * 60 + shift.start_time.minute
