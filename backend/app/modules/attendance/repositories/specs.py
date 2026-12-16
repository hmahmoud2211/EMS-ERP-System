"""List-endpoint specifications of the attendance module (API_CONVENTIONS §6)."""

from typing import Any, Final

from sqlalchemy import Date, cast, func

from app.modules.attendance.models import ScheduleAssignment, Shift, ShiftAssignment, WorkSchedule
from app.modules.organizations.interface import RecordStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STATUSES: Final = tuple(RecordStatus)
_STRING, _CHOICE, _UUID, _DATE = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATE,
)


def _last_day(model: type[ScheduleAssignment | ShiftAssignment]) -> Any:
    """The last day, which is later than any date for a schedule given for good. So whoever has one
    on a day are `starts_on__lte=<it>&last_day__gte=<it>`."""
    return func.coalesce(model.ends_on, cast("infinity", Date))


SHIFT_SPEC = QuerySpec(
    tiebreaker=Shift.id,
    default_sort=("code",),
    filters=(FilterField("status", Shift.status, _CHOICE, choices=_STATUSES),),
    sorts=(
        SortField("code", Shift.code, _STRING),
        SortField("name_en", Shift.name_en, _STRING, nullable=True),
        SortField("name_ar", Shift.name_ar, _STRING, nullable=True),
    ),
    search_columns=(Shift.code, Shift.name_en, Shift.name_ar),
)

WORK_SCHEDULE_SPEC = QuerySpec(
    tiebreaker=WorkSchedule.id,
    default_sort=("code",),
    filters=(FilterField("status", WorkSchedule.status, _CHOICE, choices=_STATUSES),),
    sorts=(
        SortField("code", WorkSchedule.code, _STRING),
        SortField("name_en", WorkSchedule.name_en, _STRING, nullable=True),
        SortField("name_ar", WorkSchedule.name_ar, _STRING, nullable=True),
    ),
    search_columns=(WorkSchedule.code, WorkSchedule.name_en, WorkSchedule.name_ar),
)

SCHEDULE_ASSIGNMENT_SPEC = QuerySpec(
    tiebreaker=ScheduleAssignment.id,
    default_sort=("-starts_on",),
    filters=(
        FilterField("employee_id", ScheduleAssignment.employee_id, _UUID),
        FilterField("work_schedule_id", ScheduleAssignment.work_schedule_id, _UUID),
        FilterField(
            "business_location_id", ScheduleAssignment.business_location_id, _UUID, nullable=True
        ),
        FilterField("starts_on", ScheduleAssignment.starts_on, _DATE),
        FilterField("last_day", _last_day(ScheduleAssignment), _DATE),
    ),
    sorts=(SortField("starts_on", ScheduleAssignment.starts_on, _DATE),),
)

SHIFT_ASSIGNMENT_SPEC = QuerySpec(
    tiebreaker=ShiftAssignment.id,
    default_sort=("-starts_on",),
    filters=(
        FilterField("employee_id", ShiftAssignment.employee_id, _UUID),
        FilterField("shift_id", ShiftAssignment.shift_id, _UUID, nullable=True),
        FilterField(
            "business_location_id", ShiftAssignment.business_location_id, _UUID, nullable=True
        ),
        FilterField("starts_on", ShiftAssignment.starts_on, _DATE),
        FilterField("last_day", _last_day(ShiftAssignment), _DATE),
    ),
    sorts=(SortField("starts_on", ShiftAssignment.starts_on, _DATE),),
)
