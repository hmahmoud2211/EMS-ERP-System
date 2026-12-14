"""Permissions, roles, and role assignments (DATABASE_SCHEMA §5).

- `permissions` mirrors the code registry. The sync adds and refreshes rows, and marks a row
  deprecated, never deleted, when its code leaves the registry.
- A role without an organization is group-wide: the seeded templates and the system role. An
  organization's custom roles carry its id.
- An assignment gives one user one role in one organization, optionally narrowed to a branch or a
  department. `created_by_id` is who granted it. Revoking keeps the row.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    false,
    text,
    true,
)
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.modules.access.enums import AssignmentScope
from app.modules.organizations.interface import Organization
from app.modules.users.interface import User, UserType
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check
from app.shared.models.tenant import TenantMixin
from app.shared.services.scope import DataScope

__all__ = ["Organization", "Permission", "Role", "RoleAssignment", "RolePermission", "User"]

PERMISSION_CODE_PATTERN = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){1,2}$"


class Permission(UuidPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(String(100), unique=True, sort_order=-80)
    module_id: Mapped[str] = mapped_column(String(50))
    resource: Mapped[str | None] = mapped_column(String(50))
    action: Mapped[str] = mapped_column(String(50))
    description_en: Mapped[str] = mapped_column(Text)
    description_ar: Mapped[str] = mapped_column(Text)
    is_sensitive: Mapped[bool] = mapped_column(server_default=false())
    scope_applicable: Mapped[bool] = mapped_column(server_default=true())
    deprecated_at: Mapped[datetime | None]

    __table_args__ = (CheckConstraint(f"code ~ '{PERMISSION_CODE_PATTERN}'", name="code_format"),)


class Role(UuidPrimaryKeyMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "roles"
    # A group-wide role's changes are in the deployment chain.
    __audit__ = AuditPolicy("access.role")

    # Null for group-wide roles: the templates and the system role.
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(Organization.id), sort_order=-90
    )
    code: Mapped[str] = mapped_column(String(60), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # The template the role was seeded or copied from. SoD-06 follows it to copies.
    template_code: Mapped[str | None] = mapped_column(String(60))
    is_system: Mapped[bool] = mapped_column(server_default=false())
    requires_mfa: Mapped[bool] = mapped_column(server_default=false())
    user_type: Mapped[str] = mapped_column(String(30), server_default=UserType.INTERNAL.value)

    permissions: Mapped[list[RolePermission]] = relationship(
        lazy="raise", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "code", postgresql_nulls_not_distinct=True),
        CheckConstraint("code ~ '^[a-z][a-z0-9_]{1,59}$'", name="code_format"),
        enum_check("user_type", UserType),
        any_present("name_present", "name_en", "name_ar"),
    )


def _role_organization(session: Session, grant: RolePermission) -> uuid.UUID | None:
    """A grant is in its role's chain. The role is already in the session: it was loaded to change
    its grants."""
    role = session.get(Role, grant.role_id)
    return role.organization_id if role is not None else None


class RolePermission(Base):
    __tablename__ = "role_permissions"
    __audit__ = AuditPolicy(
        "access.role_permission", organization=_role_organization, entity_id="role_id"
    )

    role_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Role.id, ondelete="CASCADE"), primary_key=True
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Permission.id), primary_key=True)
    data_scope: Mapped[str] = mapped_column(String(20))

    permission: Mapped[Permission] = relationship(lazy="raise", viewonly=True)

    __table_args__ = (
        enum_check("data_scope", DataScope),
        Index("ix_role_permissions_permission_id", "permission_id"),
    )


class RoleAssignment(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "role_assignments"
    __audit__ = AuditPolicy("access.role_assignment")

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id), sort_order=-85)
    role_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(Role.id), sort_order=-85)
    scope_type: Mapped[str] = mapped_column(String(20))
    # The branch or department; null for the whole organization. Checked by the service.
    scope_id: Mapped[uuid.UUID | None]
    valid_from: Mapped[date | None]
    valid_until: Mapped[date | None]
    revoked_at: Mapped[datetime | None]
    # Who revoked it; null when it was revoked outside a request, for example by a command.
    revoked_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey(User.id))

    role: Mapped[Role] = relationship(lazy="raise", viewonly=True)

    __table_args__ = (
        enum_check("scope_type", AssignmentScope),
        CheckConstraint(
            f"(scope_type = '{AssignmentScope.ORGANIZATION.value}') = (scope_id IS NULL)",
            name="scope_id_matches_type",
        ),
        CheckConstraint(
            "valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from",
            name="validity_order",
        ),
        # One live assignment per user, role, and place; revoked rows are history.
        Index(
            "uq_role_assignments_active",
            "user_id",
            "role_id",
            "organization_id",
            "scope_type",
            "scope_id",
            unique=True,
            postgresql_where=text("revoked_at IS NULL"),
            postgresql_nulls_not_distinct=True,
        ),
        # The target of composite foreign keys from other tenant tables (D-054).
        UniqueConstraint("organization_id", "id"),
        Index("ix_role_assignments_organization_id_user_id", "organization_id", "user_id"),
        Index("ix_role_assignments_role_id", "role_id"),
    )
