"""List-endpoint specifications of the timesheets module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.employees.interface import employee_text
from app.modules.organizations.interface import RecordStatus
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.models import ActivityCode, Timesheet
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

ACTIVITY_SPEC: Final = QuerySpec(
    tiebreaker=ActivityCode.id,
    default_sort=("code",),
    filters=(
        FilterField("status", ActivityCode.status, FieldType.CHOICE, choices=tuple(RecordStatus)),
    ),
    sorts=(
        SortField("code", ActivityCode.code, FieldType.STRING),
        SortField("name_en", ActivityCode.name_en, FieldType.STRING, nullable=True),
        SortField("name_ar", ActivityCode.name_ar, FieldType.STRING, nullable=True),
    ),
    search_columns=(ActivityCode.code, ActivityCode.name_en, ActivityCode.name_ar),
)

TIMESHEET_SPEC: Final = QuerySpec(
    tiebreaker=Timesheet.id,
    default_sort=("-week_starts_on",),
    filters=(
        FilterField("employee_id", Timesheet.employee_id, FieldType.UUID),
        FilterField("status", Timesheet.status, FieldType.CHOICE, choices=tuple(TimesheetStatus)),
        FilterField("week_starts_on", Timesheet.week_starts_on, FieldType.DATE),
    ),
    sorts=(
        SortField("week_starts_on", Timesheet.week_starts_on, FieldType.DATE),
        SortField("created_at", Timesheet.created_at, FieldType.DATETIME),
    ),
    search_columns=(Timesheet.number, employee_text(Timesheet.employee_id)),
)
