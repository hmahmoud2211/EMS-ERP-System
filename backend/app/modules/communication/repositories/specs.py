"""List-endpoint specifications of the communication module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.communication.enums import AnnouncementStatus
from app.modules.communication.models import Announcement
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_SEARCHED: Final = (Announcement.title_en, Announcement.title_ar)
_OF_DEPARTMENT: Final = FilterField(
    "department_id", Announcement.department_id, FieldType.UUID, nullable=True
)

# What somebody is told now, newest first.
READ_SPEC: Final = QuerySpec(
    tiebreaker=Announcement.id,
    default_sort=("-published_at",),
    filters=(_OF_DEPARTMENT,),
    sorts=(
        SortField("published_at", Announcement.published_at, FieldType.DATETIME, nullable=True),
    ),
    search_columns=_SEARCHED,
)

# What somebody may publish, whatever its status, the last written first.
MANAGED_SPEC: Final = QuerySpec(
    tiebreaker=Announcement.id,
    default_sort=("-created_at",),
    filters=(
        _OF_DEPARTMENT,
        FilterField(
            "status", Announcement.status, FieldType.CHOICE, choices=tuple(AnnouncementStatus)
        ),
    ),
    sorts=(SortField("created_at", Announcement.created_at, FieldType.DATETIME),),
    search_columns=_SEARCHED,
)
