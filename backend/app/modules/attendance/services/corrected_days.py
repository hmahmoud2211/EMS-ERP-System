"""Giving a day the stays it should have had (D-104).

What was recorded before isn't edited or deleted: it names the correction that took its place, and
counts no more.
"""

import uuid
from collections.abc import Sequence
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.attendance.enums import CheckMethod, WorkMode
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import AttendanceCorrection, CorrectionStay, Stay
from app.modules.attendance.moments import closes_at, is_over, opens_at
from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.repositories.requests import CorrectionStays
from app.modules.attendance.schemas.requests import CorrectedStay
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.location_checks import check_locations
from app.modules.attendance.services.plans import plans
from app.modules.attendance.services.record_keeping import RecordKeeper
from app.modules.employees.interface import employees_in
from app.shared.schemas.period import Period
from app.shared.services.scope import DataScope, OrgScope


class CorrectedDay:
    """One day of an employee, whose lock the caller holds."""

    def __init__(self, keeper: RecordKeeper, employee_id: uuid.UUID, day: PlannedDay) -> None:
        self.keeper = keeper
        self.session = keeper.session
        self.organization_id = keeper.organization_id
        self.employee_id = employee_id
        self.day = day

    @classmethod
    async def of(
        cls,
        session: AsyncSession,
        organization_id: uuid.UUID,
        employee_id: uuid.UUID,
        on: date,
        now: datetime,
    ) -> CorrectedDay:
        """`409 attendance.not_employed` for a day they aren't employed on."""
        scope = OrgScope(organization_id, DataScope.ORGANIZATION)
        employed = await employees_in(session, scope, [employee_id])
        planned = await plans(session, organization_id, employed, Period(on, on))
        if not planned.get(employee_id):
            raise attendance_error(AttendanceError.NOT_EMPLOYED)
        keeper = RecordKeeper(
            session, organization_id, await settings_of(session, organization_id), now
        )
        return cls(keeper, employee_id, planned[employee_id][0])

    async def check_over(self) -> None:
        """What is still being recorded isn't corrected: the next check-out would change it."""
        recorded = await self.keeper.recorded(self.employee_id, self.day.date)
        if recorded is None:
            over = is_over(self.day, self.keeper.now)
        else:
            record, _ = recorded
            over = record.closed_at is not None or record.closes_at <= self.keeper.now
        if not over:
            raise attendance_error(AttendanceError.DAY_STILL_OPEN)

    async def check(self, stays: Sequence[CorrectedStay]) -> None:
        """They follow one another, belong to the day, and have passed."""
        work = self.day.work
        end = work.ends_at if work is not None else None
        earliest = opens_at(self.day)
        latest = closes_at(self.day.date, self.day.timezone, end)
        details: list[ErrorDetail] = []
        for index, stay in enumerate(stays):
            until = min(
                closes_at(self.day.date, self.day.timezone, end, stay.check_in_at), self.keeper.now
            )
            if not earliest <= stay.check_in_at <= latest:
                details.append(_outside(f"stays.{index}.check_in_at", earliest, latest))
            elif not stay.check_in_at < stay.check_out_at <= until:
                details.append(_outside(f"stays.{index}.check_out_at", stay.check_in_at, until))
            if stay.work_mode is WorkMode.REMOTE and stay.business_location_id is not None:
                field = f"stays.{index}.business_location_id"
                details.append(field_detail(field, FieldErrorCode.INVALID_CHOICE))
            earliest = max(earliest, stay.check_out_at)
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        named = {
            f"stays.{index}.business_location_id": stay.business_location_id
            for index, stay in enumerate(stays)
        }
        await check_locations(self.session, self.organization_id, named)

    async def check_free(self, stays: Sequence[CorrectedStay] | Sequence[CorrectionStay]) -> None:
        """Nobody is in two places at once: not on two days either."""
        for stay in stays:
            if await self.keeper.repository.stays_meeting(
                self.employee_id, stay.check_in_at, stay.check_out_at, except_on=self.day.date
            ):
                raise attendance_error(AttendanceError.STAYS_OVERLAP)

    async def apply(self, correction: AttendanceCorrection) -> None:
        """The day is over with it, whatever was recorded."""
        asked = (await CorrectionStays(self.session, self.organization_id).of([correction.id]))[
            correction.id
        ]
        await self.check_free(asked)
        recorded = await self.keeper.recorded(self.employee_id, self.day.date)
        record, before = recorded or (self.keeper.begin(self.employee_id, self.day), [])
        for stay in before:
            stay.replaced_by_id = correction.id
        await self.session.flush()  # Before what takes their place: no two stays meet.
        stays = [self._stay(record.id, correction.id, each) for each in asked]
        record.closed_at = record.closed_at or self.keeper.now
        self.keeper.settle(record, stays)
        await self.keeper.keep(record, *stays)

    def _stay(self, record_id: uuid.UUID, correction_id: uuid.UUID, asked: CorrectionStay) -> Stay:
        return Stay(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            attendance_record_id=record_id,
            employee_id=self.employee_id,
            check_in_at=asked.check_in_at,
            check_out_at=asked.check_out_at,
            check_in_received_at=self.keeper.now,
            check_out_received_at=self.keeper.now,
            check_in_method=CheckMethod.MANUAL,
            check_out_method=CheckMethod.MANUAL,
            work_mode=asked.work_mode,
            business_location_id=asked.business_location_id,
            correction_id=correction_id,
        )


def _outside(field: str, earliest: datetime, latest: datetime) -> ErrorDetail:
    bounds = {"min": earliest.isoformat(), "max": latest.isoformat()}
    return field_detail(field, FieldErrorCode.OUT_OF_RANGE, bounds)
