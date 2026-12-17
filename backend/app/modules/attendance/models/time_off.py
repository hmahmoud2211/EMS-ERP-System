"""What employees are excused from (DATABASE_SCHEMA §15, D-107), such as approved leave.

Attendance doesn't decide it: the module that does says so through `interface.py`, and each day
names the record it comes from. So attendance needs none of those modules to count a day.
"""

import uuid
from datetime import date

from sqlalchemy import Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.attendance.enums import DayPart
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin


class TimeOff(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """One day, or half of one. Not audited here: the record it comes from is."""

    __tablename__ = "attendance_time_off"

    employee_id: Mapped[uuid.UUID]
    work_date: Mapped[date]
    part: Mapped[str] = mapped_column(String(20))
    # `<module>.<entity>` and the id of the record that excuses them.
    source_type: Mapped[str] = mapped_column(String(80))
    source_id: Mapped[uuid.UUID]

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "employee_id", "work_date", "part"),
        Index(None, "organization_id", "source_type", "source_id"),
        enum_check("part", DayPart),
    )
