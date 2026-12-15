"""The chart of accounts, and which account each role is (DATABASE_SCHEMA §14, D-095)."""

import uuid
from typing import Final

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.modules.finance.enums import SUBTYPES, AccountRole, AccountType
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

_SUBTYPE_FITS: Final = " OR ".join(
    "(account_type = '{}' AND subtype IN ({}))".format(
        account_type.value, ", ".join(f"'{subtype.value}'" for subtype in subtypes)
    )
    for account_type, subtypes in SUBTYPES.items()
)


class Account(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """A node of the chart of accounts. Only a leaf can be postable (I-8): the others add up what
    is under them. `path` lists the ids from the root (`app.shared.services.tree`)."""

    __tablename__ = "accounts"
    __audit__ = AuditPolicy("finance.account")

    code: Mapped[str] = mapped_column(String(20))
    parent_id: Mapped[uuid.UUID | None]
    path: Mapped[str] = mapped_column(Text)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    account_type: Mapped[str] = mapped_column(String(20))
    # A postable account has one.
    subtype: Mapped[str | None] = mapped_column(String(40))
    is_postable: Mapped[bool]
    # Its lines are in this currency only. Null: in any.
    currency_code: Mapped[str | None] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    status: Mapped[str] = mapped_column(String(20), server_default=RecordStatus.ACTIVE.value)

    parent: Mapped[Account | None] = relationship(
        primaryjoin="remote(Account.id) == foreign(Account.parent_id)",
        viewonly=True,
        lazy="raise",
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        same_organization("parent_id", "accounts"),
        Index(None, "organization_id", "parent_id"),
        Index("ix_accounts_path", "path", postgresql_ops={"path": "text_pattern_ops"}),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("account_type", AccountType),
        enum_check("status", RecordStatus),
        CheckConstraint(f"subtype IS NULL OR {_SUBTYPE_FITS}", name="subtype_fits_type"),
        CheckConstraint("subtype IS NOT NULL OR NOT is_postable", name="postable_has_subtype"),
        CheckConstraint("parent_id <> id", name="not_own_parent"),
    )


class AccountRoleMapping(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """The account a role stands for in the organization. A role without a row has none."""

    __tablename__ = "account_roles"
    __audit__ = AuditPolicy("finance.account_role")

    role: Mapped[str] = mapped_column(String(40))
    account_id: Mapped[uuid.UUID]

    __table_args__ = (
        UniqueConstraint("organization_id", "role"),
        UniqueConstraint("organization_id", "id"),
        same_organization("account_id", "accounts"),
        Index(None, "organization_id", "account_id"),
        enum_check("role", AccountRole),
    )
