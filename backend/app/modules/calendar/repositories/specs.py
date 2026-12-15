"""List-endpoint specifications of the calendar module (API_CONVENTIONS §6)."""

from app.modules.calendar.enums import CalendarEventType, EventStatus, EventVisibility
from app.modules.calendar.models import CalendarEvent, PublicHoliday, WorkCalendar
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

# A window of the calendar is `ends_at__gte=<its start>&starts_at__lt=<its end>`.
EVENT_SPEC = QuerySpec(
    tiebreaker=CalendarEvent.id,
    default_sort=("starts_at",),
    filters=(
        FilterField("starts_at", CalendarEvent.starts_at, FieldType.DATETIME),
        FilterField("ends_at", CalendarEvent.ends_at, FieldType.DATETIME),
        FilterField(
            "event_type",
            CalendarEvent.event_type,
            FieldType.CHOICE,
            choices=tuple(CalendarEventType),
        ),
        FilterField(
            "visibility",
            CalendarEvent.visibility,
            FieldType.CHOICE,
            choices=tuple(EventVisibility),
        ),
        FilterField("status", CalendarEvent.status, FieldType.CHOICE, choices=tuple(EventStatus)),
        FilterField("department_id", CalendarEvent.department_id, FieldType.UUID, nullable=True),
        FilterField("organizer_user_id", CalendarEvent.organizer_user_id, FieldType.UUID),
    ),
    sorts=(
        SortField("starts_at", CalendarEvent.starts_at, FieldType.DATETIME),
        SortField("title", CalendarEvent.title, FieldType.STRING),
        SortField("created_at", CalendarEvent.created_at, FieldType.DATETIME),
    ),
    search_columns=(CalendarEvent.title, CalendarEvent.location),
)

WORK_CALENDAR_SPEC = QuerySpec(
    tiebreaker=WorkCalendar.id,
    default_sort=("created_at",),
    filters=(FilterField("is_default", WorkCalendar.is_default, FieldType.BOOLEAN),),
    sorts=(SortField("created_at", WorkCalendar.created_at, FieldType.DATETIME),),
    search_columns=(WorkCalendar.name_en, WorkCalendar.name_ar),
)

HOLIDAY_SPEC = QuerySpec(
    tiebreaker=PublicHoliday.id,
    default_sort=("starts_on",),
    filters=(
        FilterField("starts_on", PublicHoliday.starts_on, FieldType.DATE),
        FilterField("ends_on", PublicHoliday.ends_on, FieldType.DATE),
    ),
    sorts=(SortField("starts_on", PublicHoliday.starts_on, FieldType.DATE),),
    search_columns=(PublicHoliday.name_en, PublicHoliday.name_ar),
)
