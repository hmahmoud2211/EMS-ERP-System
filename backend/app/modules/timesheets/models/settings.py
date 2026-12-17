"""How an organization counts its weeks (D-109)."""

from typing import Final

from sqlalchemy import SmallInteger, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import between
from app.shared.models.tenant import TenantMixin

# Sunday, as in the app's calendar.
DEFAULT_WEEK_START: Final = 7
WEEKDAY_RANGE: Final = (1, 7)


class TimesheetSettings(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One row per organization, once it has chosen anything."""

    __tablename__ = "timesheet_settings"
    __audit__ = AuditPolicy("timesheets.settings")

    # The ISO weekday that begins a week. It stays once there is a sheet.
    week_start: Mapped[int] = mapped_column(
        SmallInteger, server_default=text(str(DEFAULT_WEEK_START))
    )

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        between("week_start", WEEKDAY_RANGE),
    )
