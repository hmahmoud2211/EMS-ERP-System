"""What employees can ask departments for (DATABASE_SCHEMA §24, D-111).

A service is a generic request type, with its names, form, and approval, and what happens once the
request is approved: which department does it, and within how many days.
"""

import uuid
from typing import Final

from sqlalchemy import Index, SmallInteger, String, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.employee_services.enums import ServiceCategory
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

TARGET_DAYS_RANGE: Final = (0, 365)


class EmployeeService(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "employee_services"
    __audit__ = AuditPolicy("employee_services.service")

    request_type_id: Mapped[uuid.UUID]
    category: Mapped[str] = mapped_column(String(20))
    # Who does it.
    department_id: Mapped[uuid.UUID]
    # Calendar days from the approval. None: no date is promised.
    target_days: Mapped[int | None] = mapped_column(SmallInteger)
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        same_organization("request_type_id", "request_types"),
        same_organization("department_id", "departments"),
        UniqueConstraint("organization_id", "request_type_id"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "department_id"),
        enum_check("category", ServiceCategory),
        between("target_days", TARGET_DAYS_RANGE),
    )
