"""How an organization counts its leave years (D-107)."""

from datetime import date
from typing import Final

from sqlalchemy import SmallInteger, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import between
from app.shared.models.tenant import TenantMixin

DEFAULT_YEAR_START_MONTH: Final = 1


class LeaveSettings(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One row per organization, once it has chosen anything."""

    __tablename__ = "leave_settings"
    __audit__ = AuditPolicy("leave.settings")

    # The month whose first day begins a leave year. It stays once days were given by it.
    year_start_month: Mapped[int] = mapped_column(
        SmallInteger, server_default=text(str(DEFAULT_YEAR_START_MONTH))
    )
    # The last day of the last leave year that was completed. What it gave and what expired in it
    # stay, whatever its policies or its employees' branches are by now.
    closed_through: Mapped[date | None]

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        between("year_start_month", (1, 12)),
    )
