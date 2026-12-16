"""Schemas for checking in and out (D-104)."""

import uuid
from typing import Annotated, Final

from pydantic import AwareDatetime, Field

from app.modules.attendance.enums import WorkMode
from app.shared.schemas.base import RequestSchema

_OCCURRED_AT: Final = (
    "When it happened, if the phone had no connection then. Left out: now. The server keeps when"
    " it heard of it too"
)
_POSITION: Final = (
    "Only while the app says the location is asked for (`location_check` of"
    " `GET /me/attendance`). Otherwise it is ignored"
)
OccurredAt = Annotated[AwareDatetime | None, Field(description=_OCCURRED_AT)]


class Position(RequestSchema):
    """Where the device is at that moment, in decimal degrees (WGS 84). It is compared with the
    business locations and never kept."""

    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    accuracy_meters: float = Field(
        ge=0, le=1_000_000, allow_inf_nan=False, description="As the device gives it"
    )


class CheckIn(RequestSchema):
    occurred_at: OccurredAt = None
    work_mode: WorkMode | None = Field(
        default=None, description="Left out: as planned, or `office` when nothing is"
    )
    business_location_id: uuid.UUID | None = Field(
        default=None, description="Where they say they are. Not for remote work"
    )
    position: Position | None = Field(default=None, description=_POSITION)


class CheckOut(RequestSchema):
    occurred_at: OccurredAt = None
    position: Position | None = Field(default=None, description=_POSITION)
