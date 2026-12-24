"""Where stock is kept (DATABASE_SCHEMA §20, D-162)."""

import uuid

from sqlalchemy import Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.inventory.models.catalogs import CatalogEntry, catalog_rules
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin


class Warehouse(CatalogEntry):
    """Of one branch, always the same one: whoever sees the branch's stock sees its history."""

    __tablename__ = "warehouses"
    __audit__ = AuditPolicy("inventory.warehouse")

    branch_id: Mapped[uuid.UUID]
    address: Mapped[str | None] = mapped_column(String(300))

    __table_args__ = (
        *catalog_rules(),
        same_organization("branch_id", "branches"),
        Index(None, "organization_id", "branch_id"),
    )


class StorageLocation(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A bin: a shelf, a rack, a cage. Everything in stock is in one."""

    __tablename__ = "storage_locations"
    __audit__ = AuditPolicy("inventory.storage_location")

    warehouse_id: Mapped[uuid.UUID]
    # What is in it can't be used: it is neither issued nor reserved. It never changes, so moving
    # stock into such a bin is what says that it is damaged.
    holds_damaged: Mapped[bool] = mapped_column(server_default="false")
    code: Mapped[str] = mapped_column(String(20))
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )

    __table_args__ = (
        same_organization("warehouse_id", "warehouses", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "warehouse_id", "code"),
        enum_check("status", RecordStatus),
    )
