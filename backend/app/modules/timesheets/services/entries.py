"""The entries of a week (D-109): what they may be, and keeping them."""

import uuid
from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.employees.interface import Employment
from app.modules.organizations.interface import CostCenter, find_all
from app.modules.timesheets.models import ActivityCode, Timesheet, TimesheetEntry
from app.modules.timesheets.models.sheets import MINUTES_IN_A_DAY
from app.modules.timesheets.schemas.sheets import TimesheetEntryWrite
from app.modules.timesheets.weeks import Week
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck, apply

_COLUMNS: Final = ("work_date", "activity_code_id", "cost_center_id", "minutes", "note")


@dataclass(frozen=True, slots=True)
class DaysWorked:
    """The days a sheet can have entries for: those of its week that have begun, and that its
    employee works here."""

    first: date
    last: date

    @classmethod
    def of(cls, week: Week, employment: Employment, today: date) -> DaysWorked:
        ends = [week.end, today]
        if employment.left_on is not None:
            ends.append(employment.left_on)
        return cls(max(week.start, employment.joined_on), min(ends))

    @property
    def any(self) -> bool:
        return self.first <= self.last


def in_order(entries: Sequence[TimesheetEntryWrite]) -> list[dict[str, Any]]:
    """By day, and within a day as they were sent."""
    return [each.model_dump() for each in sorted(entries, key=lambda each: each.work_date)]


def same(rows: Sequence[TimesheetEntry], entries: Sequence[dict[str, Any]]) -> bool:
    return [{name: getattr(row, name) for name in _COLUMNS} for row in rows] == list(entries)


async def check_entries(
    session: AsyncSession,
    organization_id: uuid.UUID,
    entries: Sequence[TimesheetEntryWrite],
    days: DaysWorked,
    kept: Sequence[TimesheetEntry],
) -> None:
    """`422` on whatever can't be. An activity or cost center that is no longer active stays where
    the sheet, `kept`, already has it."""
    details = [*_out_of_reach(entries, days), *_more_than_a_day(entries)]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    activities = await RecordRepository(session, ActivityCode, organization_id).among(
        {each.activity_code_id for each in entries}
    )
    centers = await find_all(session, organization_id, CostCenter, _chosen(entries))
    known = {row.activity_code_id for row in kept} | {row.cost_center_id for row in kept}
    references = ReferenceCheck()
    for index, each in enumerate(entries):
        place = f"entries.{index}"
        if each.activity_code_id not in known:
            activity = activities.get(each.activity_code_id)
            references.check(f"{place}.activity_code_id", activity)
        if each.cost_center_id is not None and each.cost_center_id not in known:
            references.check(f"{place}.cost_center_id", centers.get(each.cost_center_id))
    references.raise_if_any()


async def write_entries(
    session: AsyncSession,
    sheet: Timesheet,
    rows: Sequence[TimesheetEntry],
    entries: Sequence[dict[str, Any]],
) -> None:
    """Only what changed is written, so the audit trail says what did."""
    current = {row.position: row for row in rows}
    for position, values in enumerate(entries, start=1):
        row = current.pop(position, None)
        if row is None:
            row = TimesheetEntry(
                organization_id=sheet.organization_id, timesheet_id=sheet.id, position=position
            )
            session.add(row)
        apply(row, values)
    for gone in current.values():
        await session.delete(gone)
    await session.flush()


def _chosen(entries: Sequence[TimesheetEntryWrite]) -> Collection[uuid.UUID]:
    return {each.cost_center_id for each in entries if each.cost_center_id is not None}


def _out_of_reach(entries: Sequence[TimesheetEntryWrite], days: DaysWorked) -> list[ErrorDetail]:
    bounds = {"min": days.first.isoformat(), "max": days.last.isoformat()}
    return [
        field_detail(f"entries.{index}.work_date", FieldErrorCode.OUT_OF_RANGE, bounds)
        for index, each in enumerate(entries)
        if not days.first <= each.work_date <= days.last
    ]


def _more_than_a_day(entries: Sequence[TimesheetEntryWrite]) -> list[ErrorDetail]:
    """At the entry that goes beyond its day's 24 hours, with what was left for it."""
    details: list[ErrorDetail] = []
    so_far: Counter[date] = Counter()
    for index, each in enumerate(entries):
        left = MINUTES_IN_A_DAY - so_far[each.work_date]
        if each.minutes > left:
            bounds = {"max": max(left, 0)}
            details.append(
                field_detail(f"entries.{index}.minutes", FieldErrorCode.OUT_OF_RANGE, bounds)
            )
        so_far[each.work_date] += each.minutes
    return details
