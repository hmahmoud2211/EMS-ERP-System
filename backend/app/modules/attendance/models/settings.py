"""How an organization counts attendance (D-104). Nothing is assumed for it: without a row nobody is
given any grace, no absence is recorded, and no location is required."""

from datetime import date
from typing import Final

from sqlalchemy import SmallInteger, UniqueConstraint, false, text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import between
from app.shared.models.tenant import TenantMixin

GRACE_MINUTES_RANGE: Final = (0, 240)
CORRECTION_DAYS_RANGE: Final = (1, 366)
OFFLINE_HOURS_RANGE: Final = (1, 336)
DEFAULT_CORRECTION_DAYS: Final = 31
DEFAULT_OFFLINE_HOURS: Final = 72


class AttendanceSettings(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One row per organization, once it has chosen anything."""

    __tablename__ = "attendance_settings"
    __audit__ = AuditPolicy("attendance.settings")

    # Up to this much late, or early to leave, counts as on time. Beyond it, all of it counts.
    late_grace_minutes: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    early_leave_grace_minutes: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    # The first day whose absences are recorded. Null: none are.
    absences_from: Mapped[date | None]
    # How many days back somebody may ask for a correction or for overtime.
    correction_days: Mapped[int] = mapped_column(
        SmallInteger, server_default=text(str(DEFAULT_CORRECTION_DAYS))
    )
    # How long a check-in or check-out may wait on a phone without a connection.
    offline_hours: Mapped[int] = mapped_column(
        SmallInteger, server_default=text(str(DEFAULT_OFFLINE_HOURS))
    )
    # Only with the location check on: nobody checks in outside the business locations.
    location_required: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        between("late_grace_minutes", GRACE_MINUTES_RANGE),
        between("early_leave_grace_minutes", GRACE_MINUTES_RANGE),
        between("correction_days", CORRECTION_DAYS_RANGE),
        between("offline_hours", OFFLINE_HOURS_RANGE),
    )
