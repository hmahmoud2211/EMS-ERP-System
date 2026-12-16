"""Checking in and out (D-104): one's own day only, and no permission needed.

A phone without a connection says later when it happened, so both moments are kept: the one it
gives, and when the server heard of it. A check-out is never refused over a location: whoever
leaves has left.
"""

import uuid
from datetime import datetime, timedelta
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.attendance.enums import CheckMethod, WorkMode
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import Stay
from app.modules.attendance.schemas.checks import CheckIn, CheckOut
from app.modules.attendance.schemas.settings import AttendanceSettingsRead
from app.modules.attendance.services.location_checks import LocationChecks, check_locations
from app.modules.attendance.services.plans import day_at
from app.modules.attendance.services.record_keeping import RecordKeeper, lock_employee
from app.modules.employees.interface import Employment

# A phone's clock may be this much ahead of the server's.
_CLOCK_AHEAD: Final = timedelta(minutes=2)


class CheckService:
    """For one employee, whose lock it takes."""

    def __init__(
        self,
        keeper: RecordKeeper,
        employment: Employment,
        settings: AttendanceSettingsRead,
        locations: LocationChecks,
    ) -> None:
        self.keeper = keeper
        self.session = keeper.session
        self.organization_id = keeper.organization_id
        self.now = keeper.now
        self.employment = employment
        self.employee_id = employment.summary.id
        self.settings = settings
        self.locations = locations

    async def check_in(self, payload: CheckIn) -> None:
        await lock_employee(self.session, self.employee_id)
        at = self._moment(payload.occurred_at)
        if not self.employment.is_active:
            raise attendance_error(AttendanceError.NOT_EMPLOYED)
        day = await day_at(self.session, self.organization_id, self.employment, at)
        if day is None:
            raise attendance_error(AttendanceError.NOT_EMPLOYED)
        last = await self.keeper.repository.last_stay(self.employee_id)
        if last is not None and at < (last.check_out_at or last.check_in_at):
            raise attendance_error(AttendanceError.OUT_OF_ORDER)
        planned = day.work.work_mode if day.work is not None else None
        mode = payload.work_mode or planned or WorkMode.OFFICE
        location_id = payload.business_location_id
        await self._check_said(location_id, mode)
        place = await self.locations.at_check_in(payload.position, mode, planned)
        recorded = await self.keeper.recorded(self.employee_id, day.date)
        if last is not None and last.check_out_at is None:
            if recorded is not None and last.attendance_record_id == recorded[0].id:
                raise attendance_error(AttendanceError.ALREADY_CHECKED_IN)
            await self._leave_open(last)
        record, stays = recorded or (self.keeper.begin(self.employee_id, day), [])
        stay = Stay(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            attendance_record_id=record.id,
            employee_id=self.employee_id,
            check_in_at=at,
            check_in_received_at=self.now,
            check_in_method=CheckMethod.MOBILE,
            work_mode=mode,
            business_location_id=location_id,
        )
        if place is not None:
            stay.check_in_place = place.result
            stay.check_in_distance_meters = place.distance_meters
            # Where they are goes before where they say they are.
            stay.business_location_id = place.location.id if place.location else location_id
        self.keeper.settle(record, [*stays, stay], reopen=True)
        await self.keeper.keep(record, stay)
        await self.session.commit()

    async def check_out(self, payload: CheckOut) -> None:
        """Of the day they are checked in on, also one that was closed meanwhile: a phone may have
        been offline."""
        await lock_employee(self.session, self.employee_id)
        at = self._moment(payload.occurred_at)
        stay = await self.keeper.repository.last_stay(self.employee_id)
        if stay is None or stay.check_out_at is not None:
            raise attendance_error(AttendanceError.NOT_CHECKED_IN)
        if at <= stay.check_in_at:
            raise attendance_error(AttendanceError.OUT_OF_ORDER)
        record, stays = await self.keeper.of_stay(stay)
        if at > record.closes_at:
            raise attendance_error(AttendanceError.CHECK_OUT_TOO_LATE)
        place = await self.locations.at_check_out(payload.position, WorkMode(stay.work_mode))
        stay.check_out_at = at
        stay.check_out_received_at = self.now
        stay.check_out_method = CheckMethod.MOBILE
        if place is not None:
            stay.check_out_place = place.result
            stay.check_out_distance_meters = place.distance_meters
        self.keeper.settle(record, stays)
        await self.session.commit()

    def _moment(self, occurred_at: datetime | None) -> datetime:
        if occurred_at is None:
            return self.now
        if occurred_at > self.now + _CLOCK_AHEAD:
            detail = field_detail(
                "occurred_at", FieldErrorCode.OUT_OF_RANGE, {"max": self.now.isoformat()}
            )
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if occurred_at < self.now - timedelta(hours=self.settings.offline_hours):
            raise attendance_error(AttendanceError.TOO_OLD)
        return min(occurred_at, self.now)

    async def _check_said(self, location_id: uuid.UUID | None, mode: WorkMode) -> None:
        if location_id is not None and mode is WorkMode.REMOTE:
            detail = field_detail("business_location_id", FieldErrorCode.INVALID_CHOICE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        named = {"business_location_id": location_id}
        await check_locations(self.session, self.organization_id, named)

    async def _leave_open(self, stay: Stay) -> None:
        """They came again without having checked out: the day before is closed as it is."""
        record, stays = await self.keeper.of_stay(stay)
        if record.closed_at is None:
            await self.keeper.close(record, stays)
