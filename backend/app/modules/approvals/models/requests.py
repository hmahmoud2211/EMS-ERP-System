"""Request types, dynamic forms, and generic requests (DATABASE_SCHEMA §9, D-026, D-090).

- `form_definitions`: an organization's form; `form_versions` its versions, edited as a draft and
  frozen once published, like workflow versions. A version's `schema` holds allowlisted field
  types only, checked when saved.
- `request_types`: what employees may raise: the form that captures it, for a generic request, the
  workflow that routes it, and the department it is for, if not everyone (D-111).
- `generic_requests`: a request of a configurable type. Its values are JSON, checked against the
  form version it was created under, which it keeps (D-026). It is numbered when first submitted.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Final

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.approvals.enums import RequestStatus, VersionStatus
from app.modules.approvals.models.columns import CODE_PATTERN
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import (
    any_present,
    between,
    enum_check,
    same_organization,
    search_column,
    search_index,
)
from app.shared.models.reference import Currency
from app.shared.models.tenant import TenantMixin
from app.shared.services.approvables import ENTITY_TYPE_PATTERN

GENERIC_REQUEST: Final = "approvals.generic_request"
ICON_PATTERN: Final = "^[a-z0-9]+(-[a-z0-9]+)*$"
DISPLAY_ORDER_RANGE: Final = (0, 999)
DESCRIPTION_MAX_LENGTH: Final = 1000
NUMBER_MAX_LENGTH: Final = 40


class FormDefinition(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "form_definitions"
    __audit__ = AuditPolicy("approvals.form_definition")

    code: Mapped[str] = mapped_column(String(60), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(f"code ~ '{CODE_PATTERN}'", name="code_format"),
        any_present("name_present", "name_en", "name_ar"),
    )


class FormVersion(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "form_versions"
    __audit__ = AuditPolicy("approvals.form_version")

    form_definition_id: Mapped[uuid.UUID]
    version_no: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))
    # `{"sections": [...]}`, as `schemas/forms.py` describes it.
    schema: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default='{"sections": []}')
    published_at: Mapped[datetime | None]
    published_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))

    __table_args__ = (
        same_organization("form_definition_id", "form_definitions"),
        UniqueConstraint("form_definition_id", "version_no"),
        UniqueConstraint("organization_id", "id"),
        # At most one draft and one published version per form.
        Index(
            "uq_form_versions_draft",
            "form_definition_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
        Index(
            "uq_form_versions_published",
            "form_definition_id",
            unique=True,
            postgresql_where=text("status = 'published'"),
        ),
        Index(None, "organization_id", "form_definition_id"),
        CheckConstraint("version_no >= 1", name="version_no_positive"),
        CheckConstraint("(status = 'draft') = (published_at IS NULL)", name="published_at_matches"),
        enum_check("status", VersionStatus),
    )


class RequestType(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "request_types"
    __audit__ = AuditPolicy("approvals.request_type")

    code: Mapped[str] = mapped_column(String(60), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    description_en: Mapped[str | None] = mapped_column(Text)
    description_ar: Mapped[str | None] = mapped_column(Text)
    # A type a module registered: `approvals.generic_request`, or a module's own record.
    entity_type: Mapped[str] = mapped_column(String(100))
    # The form a generic request is captured with; a module's own record has its own screen.
    form_definition_id: Mapped[uuid.UUID | None]
    workflow_definition_id: Mapped[uuid.UUID]
    # Whom it is offered to: those who work in the department, or in one under it. None: everyone.
    department_id: Mapped[uuid.UUID | None]
    # An icon name the app knows; it shows a neutral one for a name it doesn't.
    icon: Mapped[str | None] = mapped_column(String(60))
    display_order: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    active: Mapped[bool] = mapped_column(server_default=true())

    __table_args__ = (
        same_organization("form_definition_id", "form_definitions"),
        same_organization("workflow_definition_id", "workflow_definitions"),
        same_organization("department_id", "departments"),
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "workflow_definition_id"),
        Index(None, "organization_id", "form_definition_id"),
        Index(None, "organization_id", "department_id"),
        CheckConstraint(f"code ~ '{CODE_PATTERN}'", name="code_format"),
        CheckConstraint(f"entity_type ~ '{ENTITY_TYPE_PATTERN}'", name="entity_type_format"),
        CheckConstraint(
            f"(entity_type = '{GENERIC_REQUEST}') = (form_definition_id IS NOT NULL)",
            name="form_for_generic_requests",
        ),
        CheckConstraint(f"icon ~ '{ICON_PATTERN}'", name="icon_format"),
        CheckConstraint(
            f"char_length(description_en) <= {DESCRIPTION_MAX_LENGTH}"
            f" AND char_length(description_ar) <= {DESCRIPTION_MAX_LENGTH}",
            name="description_length",
        ),
        between("display_order", DISPLAY_ORDER_RANGE),
        any_present("name_present", "name_en", "name_ar"),
    )


class GenericRequest(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "generic_requests"
    __audit__ = AuditPolicy("approvals.generic_request")

    request_type_id: Mapped[uuid.UUID]
    # The version it was created under, which its values are checked against for good.
    form_version_id: Mapped[uuid.UUID]
    # Allocated at the first submission (`approvals.generic_request` sequence).
    number: Mapped[str | None] = mapped_column(String(NUMBER_MAX_LENGTH))
    search_text: Mapped[str] = search_column("number")
    requester_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    values: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    # From the form's amount field, if it has one: what approval limits compare.
    amount: Mapped[Decimal | None] = mapped_column(Numeric(19, 4))
    currency_code: Mapped[str | None] = mapped_column(CHAR(3), ForeignKey(Currency.code))
    status: Mapped[str] = mapped_column(String(20))
    submitted_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("request_type_id", "request_types"),
        same_organization("form_version_id", "form_versions"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "requester_user_id", "status"),
        search_index(),
        Index(None, "organization_id", "request_type_id"),
        CheckConstraint("(amount IS NULL) = (currency_code IS NULL)", name="amount_has_currency"),
        # A request leaves `draft` at its first submission, and never goes back.
        CheckConstraint("(status = 'draft') = (number IS NULL)", name="number_once_submitted"),
        CheckConstraint("(status = 'draft') = (submitted_at IS NULL)", name="submitted_at_matches"),
        enum_check("status", RequestStatus),
    )
