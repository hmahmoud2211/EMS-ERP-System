"""Calendar events and the people invited to them (DATABASE_SCHEMA §12, D-093).

An all-day event is on dates, which are the same everywhere; a timed one is at instants. Both
have `starts_at` and `ends_at`, so one range query finds either: an all-day event's are the first
and last midnight of its dates in the organization's time zone.
"""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.calendar.enums import (
    AttendeeResponse,
    CalendarEventType,
    EventStatus,
    EventVisibility,
)
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    between,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.tenant import TenantMixin

# The entity type of an event, for its notifications.
EVENT_TYPE: Final = "calendar.event"
TITLE_MAX_LENGTH: Final = 200
LOCATION_MAX_LENGTH: Final = 200
DESCRIPTION_MAX_LENGTH: Final = 2000
# Up to two weeks before.
REMIND_MINUTES_RANGE: Final = (0, 20_160)


class CalendarEvent(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "calendar_events"
    __audit__ = AuditPolicy(EVENT_TYPE, ignored=frozenset({"reminded_for"}))

    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(LOCATION_MAX_LENGTH))
    event_type: Mapped[str] = mapped_column(String(12))
    visibility: Mapped[str] = mapped_column(String(12))
    # Only of an event a department sees.
    department_id: Mapped[uuid.UUID | None]
    organizer_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(12), server_default=EventStatus.SCHEDULED.value)
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    # The first and last day of an all-day event; null for a timed one.
    starts_on: Mapped[date | None]
    ends_on: Mapped[date | None]
    remind_minutes_before: Mapped[int | None]
    # The start that people were last reminded of.
    reminded_for: Mapped[datetime | None]
    search_text: Mapped[str] = search_column("title", "location")

    __table_args__ = (
        same_organization("department_id", "departments"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "starts_at"),
        Index(None, "organization_id", "department_id"),
        Index(None, "organizer_user_id"),
        search_index(),
        Index(
            "ix_calendar_events_reminders",
            "starts_at",
            postgresql_where=text("remind_minutes_before IS NOT NULL AND status = 'scheduled'"),
        ),
        enum_check("event_type", CalendarEventType),
        enum_check("visibility", EventVisibility),
        enum_check("status", EventStatus),
        CheckConstraint("ends_at >= starts_at", name="times_in_order"),
        CheckConstraint("(starts_on IS NULL) = (ends_on IS NULL)", name="dates_together"),
        CheckConstraint("ends_on >= starts_on", name="dates_in_order"),
        CheckConstraint(
            "(visibility = 'department') = (department_id IS NOT NULL)", name="department_audience"
        ),
        between("remind_minutes_before", REMIND_MINUTES_RANGE),
        CheckConstraint(
            f"char_length(description) <= {DESCRIPTION_MAX_LENGTH}", name="description_length"
        ),
    )

    @property
    def all_day(self) -> bool:
        return self.starts_on is not None


class EventAttendee(TenantMixin, TimestampMixin, Base):
    """Someone invited to an event, and their answer. The organizer isn't one."""

    __tablename__ = "event_attendees"
    __audit__ = AuditPolicy("calendar.event_attendee", entity_id="calendar_event_id")

    calendar_event_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    response: Mapped[str] = mapped_column(String(12), server_default=AttendeeResponse.PENDING.value)
    responded_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("calendar_event_id", "calendar_events", ondelete="CASCADE"),
        Index(None, "organization_id", "user_id"),
        enum_check("response", AttendeeResponse),
    )
