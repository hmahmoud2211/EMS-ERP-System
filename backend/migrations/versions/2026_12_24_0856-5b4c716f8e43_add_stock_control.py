"""add stock control

Revision ID: 5b4c716f8e43
Revises: 539e564a8e0e
Create Date: 2026-12-24 08:56:43.748943+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "5b4c716f8e43"
down_revision: str | Sequence[str] | None = "539e564a8e0e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "inventory.reservations.manage": ("Reserve stock, and release it", "حجز المخزون وإلغاء حجزه"),
    "inventory.counts.manage": ("Count stock", "جرد المخزون"),
    "inventory.adjustments.approve": (
        "Approve other people's stock adjustments",
        "اعتماد تسويات المخزون التي طلبها آخرون",
    ),
    "inventory.negative_stock.approve": (
        "Approve exceptions that let stock go below zero",
        "اعتماد استثناءات نزول المخزون تحت الصفر",
    ),
}
_SENSITIVE = frozenset({"inventory.adjustments.approve", "inventory.negative_stock.approve"})
_ALL = tuple(_PERMISSIONS)
# As in the role matrix (PERMISSIONS §6.4).
_GRANTS = (
    ("super_admin", "all", _ALL),
    ("warehouse_manager", "branch", _ALL),
    ("warehouse_keeper", "branch", ("inventory.counts.manage",)),
)
# The rules of the existing tables that change: (table, name, before, after). None is no rule.
_CHECKS = (
    (
        "serial_numbers",
        "status",
        "status IN ('in_stock', 'issued')",
        "status IN ('in_stock', 'issued', 'scrapped')",
    ),
    (
        "stock_operations",
        "kind",
        "kind IN ('receipt', 'issue', 'transfer', 'return')",
        "kind IN ('receipt', 'issue', 'transfer', 'return', 'adjustment')",
    ),
    (
        "stock_operations",
        "adjustment_was_approved",
        None,
        "(adjustment_id IS NOT NULL) = (kind = 'adjustment')",
    ),
    (
        "stock_moves",
        "kind",
        "kind IN ('receipt', 'issue', 'transfer', 'return')",
        "kind IN ('receipt', 'issue', 'transfer', 'return', 'adjustment')",
    ),
    (
        "stock_moves",
        "leaves",
        "(from_location_id IS NOT NULL) = (kind IN ('issue', 'transfer'))",
        "kind = 'adjustment'"
        " OR (from_location_id IS NOT NULL) = (kind IN ('issue', 'transfer'))",
    ),
    (
        "stock_moves",
        "arrives",
        "(to_location_id IS NOT NULL) = (kind IN ('receipt', 'transfer', 'return'))",
        "kind = 'adjustment'"
        " OR (to_location_id IS NOT NULL) = (kind IN ('receipt', 'transfer', 'return'))",
    ),
    (
        "stock_moves",
        "adjusts_one_end",
        None,
        "kind <> 'adjustment' OR num_nonnulls(from_location_id, to_location_id) = 1",
    ),
    ("stock_moves", "reserved_for_an_issue", None, "reservation_id IS NULL OR kind = 'issue'"),
    (
        "stock_moves",
        "variance_arrives",
        None,
        "cost_variance = 0 OR to_location_id IS NOT NULL",
    ),
    ("stock_quants", "limit_not_negative", None, "negative_limit >= 0"),
    ("stock_quants", "never_negative", "quantity >= 0", "quantity >= -negative_limit"),
    (
        "stock_quants",
        "reserved_is_there",
        None,
        "reserved_quantity >= 0 AND reserved_quantity <= greatest(quantity, 0)",
    ),
    (
        "stock_quants",
        "serial_is_one",
        "serial_id IS NULL OR quantity <= 1",
        "serial_id IS NULL OR quantity IN (0, 1)",
    ),
    ("product_costs", "quantity_never_negative", "quantity >= 0", None),
    ("product_costs", "value_never_negative", "value >= 0", None),
    ("product_costs", "nothing_is_worth_nothing", "quantity > 0 OR value = 0", None),
    (
        "product_costs",
        "value_goes_with_quantity",
        None,
        "CASE WHEN quantity > 0 THEN value >= 0 WHEN quantity < 0 THEN value <= 0"
        " ELSE value = 0 END",
    ),
)

_permissions = sa.table(
    "permissions",
    sa.column("id", sa.Uuid),
    sa.column("code", sa.String),
    sa.column("module_id", sa.String),
    sa.column("resource", sa.String),
    sa.column("action", sa.String),
    sa.column("description_en", sa.String),
    sa.column("description_ar", sa.String),
    sa.column("is_sensitive", sa.Boolean),
    sa.column("scope_applicable", sa.Boolean),
)
_role_permissions = sa.table(
    "role_permissions",
    sa.column("role_id", sa.Uuid),
    sa.column("permission_id", sa.Uuid),
    sa.column("data_scope", sa.String),
)


def _seed() -> None:
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {row.code: row.id for row in op.get_bind().execute(templates)}
    ids = {code: uuid.uuid7() for code in _PERMISSIONS}
    rows = []
    for code, (english, arabic) in _PERMISSIONS.items():
        module_id, *middle, action = code.split(".")
        rows.append(
            {
                "id": ids[code],
                "code": code,
                "module_id": module_id,
                "resource": middle[0] if middle else None,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": code in _SENSITIVE,
                "scope_applicable": True,
            }
        )
    op.bulk_insert(_permissions, rows)
    op.bulk_insert(
        _role_permissions,
        [
            {"role_id": roles[template], "permission_id": ids[code], "data_scope": scope}
            for template, scope, codes in _GRANTS
            for code in codes
        ],
    )


def _swap_checks(*, forward: bool) -> None:
    for table, name, before, after in _CHECKS:
        old, new = (before, after) if forward else (after, before)
        if old is not None:
            op.drop_constraint(op.f(f"ck_{table}_{name}"), table, type_="check")
        if new is not None:
            op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, new)


def upgrade() -> None:
    op.create_table(
        "inventory_counts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("warehouse_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(completed_at IS NOT NULL) = (status = 'completed')",
            name=op.f("ck_inventory_counts_completed_once"),
        ),
        sa.CheckConstraint(
            "status IN ('open', 'completed', 'cancelled')", name=op.f("ck_inventory_counts_status")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_inventory_counts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_inventory_counts_organization_id_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_inventory_counts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_inventory_counts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inventory_counts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_inventory_counts_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_inventory_counts_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_inventory_counts_organization_id_warehouse_id"),
        "inventory_counts",
        ["organization_id", "warehouse_id"],
        unique=False,
    )
    op.create_index(
        "uq_inventory_counts_one_open",
        "inventory_counts",
        ["organization_id", "warehouse_id"],
        unique=True,
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_table(
        "reorder_rules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("warehouse_id", sa.Uuid(), nullable=False),
        sa.Column("minimum_quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("reorder_point", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("reorder_quantity", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "minimum_quantity >= 0", name=op.f("ck_reorder_rules_minimum_not_negative")
        ),
        sa.CheckConstraint(
            "reorder_point >= minimum_quantity", name=op.f("ck_reorder_rules_point_above_minimum")
        ),
        sa.CheckConstraint("reorder_quantity > 0", name=op.f("ck_reorder_rules_quantity_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_reorder_rules_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_reorder_rules_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_reorder_rules_organization_id_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_reorder_rules_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_reorder_rules_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reorder_rules")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_reorder_rules_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "product_id",
            "warehouse_id",
            name=op.f("uq_reorder_rules_organization_id_product_id_warehouse_id"),
        ),
    )
    op.create_table(
        "inventory_count_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("count_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("lot_number", sa.String(length=100), nullable=True),
        sa.Column("serial_number", sa.String(length=100), nullable=True),
        sa.Column("expected_quantity", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("counted_quantity", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("counted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("counted_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "counted_quantity >= 0", name=op.f("ck_inventory_count_lines_counted_not_negative")
        ),
        sa.CheckConstraint(
            "num_nulls(expected_quantity, counted_quantity, counted_at, counted_by_id) IN (0, 4)",
            name=op.f("ck_inventory_count_lines_counted_whole"),
        ),
        sa.CheckConstraint(
            "serial_number IS NULL OR counted_quantity IN (0, 1)",
            name=op.f("ck_inventory_count_lines_serial_is_one"),
        ),
        sa.ForeignKeyConstraint(
            ["counted_by_id"],
            ["users.id"],
            name=op.f("fk_inventory_count_lines_counted_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "count_id"],
            ["inventory_counts.organization_id", "inventory_counts.id"],
            name=op.f("fk_inventory_count_lines_organization_id_count_id_inventory_counts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name=op.f("fk_inventory_count_lines_organization_id_location_id_storage_locations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_inventory_count_lines_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_inventory_count_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inventory_count_lines")),
        sa.UniqueConstraint(
            "count_id",
            "location_id",
            "product_id",
            "lot_number",
            "serial_number",
            name="uq_inventory_count_lines_place",
            postgresql_nulls_not_distinct=True,
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_inventory_count_lines_organization_id_id")
        ),
    )
    op.create_table(
        "negative_stock_exceptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("lot_id", sa.Uuid(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.String(length=500), nullable=True),
        sa.Column("requested_by_id", sa.Uuid(), nullable=False),
        sa.Column("decided_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(decided_by_id IS NOT NULL) = (status IN ('approved', 'rejected', 'closed')) AND (decided_by_id IS NULL) = (decided_at IS NULL)",
            name=op.f("ck_negative_stock_exceptions_decided_by_somebody"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled', 'closed')",
            name=op.f("ck_negative_stock_exceptions_status"),
        ),
        sa.CheckConstraint(
            "decided_by_id <> requested_by_id",
            name=op.f("ck_negative_stock_exceptions_decided_by_another"),
        ),
        sa.CheckConstraint(
            "quantity > 0", name=op.f("ck_negative_stock_exceptions_quantity_positive")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_negative_stock_exceptions_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_id"],
            ["users.id"],
            name=op.f("fk_negative_stock_exceptions_decided_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name="fk_negative_stock_exceptions_location",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lot_id"],
            ["lots.organization_id", "lots.id"],
            name=op.f("fk_negative_stock_exceptions_organization_id_lot_id_lots"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_negative_stock_exceptions_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_negative_stock_exceptions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_id"],
            ["users.id"],
            name=op.f("fk_negative_stock_exceptions_requested_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_negative_stock_exceptions_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_negative_stock_exceptions")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_negative_stock_exceptions_organization_id_id")
        ),
    )
    op.create_index(
        "uq_negative_stock_exceptions_open",
        "negative_stock_exceptions",
        ["organization_id", "product_id", "location_id", "lot_id"],
        unique=True,
        postgresql_nulls_not_distinct=True,
        postgresql_where=sa.text("status IN ('pending', 'approved')"),
    )
    op.create_table(
        "stock_adjustments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("warehouse_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=20), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("count_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.String(length=500), nullable=True),
        sa.Column("requested_by_id", sa.Uuid(), nullable=False),
        sa.Column("decided_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(count_id IS NOT NULL) = (reason = 'count')",
            name=op.f("ck_stock_adjustments_reason_of_a_count"),
        ),
        sa.CheckConstraint(
            "(decided_by_id IS NOT NULL) = (status IN ('approved', 'rejected', 'closed')) AND (decided_by_id IS NULL) = (decided_at IS NULL)",
            name=op.f("ck_stock_adjustments_decided_by_somebody"),
        ),
        sa.CheckConstraint(
            "reason IN ('count', 'damage', 'loss', 'found', 'correction')",
            name=op.f("ck_stock_adjustments_reason"),
        ),
        sa.CheckConstraint("status <> 'closed'", name=op.f("ck_stock_adjustments_never_closed")),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled', 'closed')",
            name=op.f("ck_stock_adjustments_status"),
        ),
        sa.CheckConstraint(
            "decided_by_id <> requested_by_id", name=op.f("ck_stock_adjustments_decided_by_another")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_stock_adjustments_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_id"], ["users.id"], name=op.f("fk_stock_adjustments_decided_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "count_id"],
            ["inventory_counts.organization_id", "inventory_counts.id"],
            name=op.f("fk_stock_adjustments_organization_id_count_id_inventory_counts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_stock_adjustments_organization_id_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_adjustments_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_id"],
            ["users.id"],
            name=op.f("fk_stock_adjustments_requested_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_stock_adjustments_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_adjustments")),
        sa.UniqueConstraint(
            "organization_id",
            "count_id",
            name=op.f("uq_stock_adjustments_organization_id_count_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_adjustments_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_stock_adjustments_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_stock_adjustments_organization_id_warehouse_id"),
        "stock_adjustments",
        ["organization_id", "warehouse_id"],
        unique=False,
    )
    op.create_table(
        "stock_reservations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("lot_id", sa.Uuid(), nullable=True),
        sa.Column("serial_id", sa.Uuid(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column(
            "issued_quantity", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False
        ),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
        sa.Column("source_type", sa.String(length=100), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(status = 'consumed') = (issued_quantity = quantity)",
            name=op.f("ck_stock_reservations_consumed_when_issued"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'consumed', 'released')",
            name=op.f("ck_stock_reservations_status"),
        ),
        sa.CheckConstraint(
            "(source_type IS NULL) = (source_id IS NULL)",
            name=op.f("ck_stock_reservations_source_is_whole"),
        ),
        sa.CheckConstraint(
            "issued_quantity >= 0 AND issued_quantity <= quantity",
            name=op.f("ck_stock_reservations_issued_is_reserved"),
        ),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_stock_reservations_quantity_positive")),
        sa.CheckConstraint(
            "source_id IS NOT NULL OR note IS NOT NULL",
            name=op.f("ck_stock_reservations_kept_for_something"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_stock_reservations_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name="fk_stock_reservations_location",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lot_id"],
            ["lots.organization_id", "lots.id"],
            name=op.f("fk_stock_reservations_organization_id_lot_id_lots"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_stock_reservations_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "serial_id"],
            ["serial_numbers.organization_id", "serial_numbers.id"],
            name=op.f("fk_stock_reservations_organization_id_serial_id_serial_numbers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_reservations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_stock_reservations_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_reservations")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_reservations_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_stock_reservations_organization_id_location_id"),
        "stock_reservations",
        ["organization_id", "location_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_reservations_organization_id_product_id"),
        "stock_reservations",
        ["organization_id", "product_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_reservations_organization_id_source_type_source_id"),
        "stock_reservations",
        ["organization_id", "source_type", "source_id"],
        unique=False,
    )
    op.create_table(
        "stock_adjustment_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("adjustment_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("lot_number", sa.String(length=100), nullable=True),
        sa.Column("serial_number", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "quantity <> 0", name=op.f("ck_stock_adjustment_lines_quantity_not_zero")
        ),
        sa.CheckConstraint(
            "serial_number IS NULL OR abs(quantity) = 1",
            name=op.f("ck_stock_adjustment_lines_serial_is_one"),
        ),
        sa.CheckConstraint(
            "unit_cost >= 0", name=op.f("ck_stock_adjustment_lines_cost_never_negative")
        ),
        sa.CheckConstraint(
            "unit_cost IS NULL OR quantity > 0",
            name=op.f("ck_stock_adjustment_lines_cost_of_what_was_found"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "adjustment_id"],
            ["stock_adjustments.organization_id", "stock_adjustments.id"],
            name=op.f("fk_stock_adjustment_lines_organization_id_adjustment_id_stock_adjustments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name="fk_stock_adjustment_lines_location",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_stock_adjustment_lines_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_adjustment_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_adjustment_lines")),
        sa.UniqueConstraint(
            "adjustment_id",
            "position",
            name=op.f("uq_stock_adjustment_lines_adjustment_id_position"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_adjustment_lines_organization_id_id")
        ),
    )
    op.add_column("stock_moves", sa.Column("reservation_id", sa.Uuid(), nullable=True))
    op.add_column(
        "stock_moves",
        sa.Column(
            "cost_variance", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False
        ),
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_reservation_id"),
        "stock_moves",
        ["organization_id", "reservation_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_stock_moves_organization_id_reservation_id_stock_reservations"),
        "stock_moves",
        "stock_reservations",
        ["organization_id", "reservation_id"],
        ["organization_id", "id"],
    )
    op.add_column("stock_operations", sa.Column("adjustment_id", sa.Uuid(), nullable=True))
    op.create_unique_constraint(
        op.f("uq_stock_operations_organization_id_adjustment_id"),
        "stock_operations",
        ["organization_id", "adjustment_id"],
    )
    op.create_foreign_key(
        op.f("fk_stock_operations_organization_id_adjustment_id_stock_adjustments"),
        "stock_operations",
        "stock_adjustments",
        ["organization_id", "adjustment_id"],
        ["organization_id", "id"],
    )
    op.add_column(
        "stock_quants",
        sa.Column(
            "reserved_quantity",
            sa.Numeric(precision=18, scale=4),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "stock_quants",
        sa.Column(
            "negative_limit", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False
        ),
    )
    op.add_column(
        "storage_locations",
        sa.Column("holds_damaged", sa.Boolean(), server_default="false", nullable=False),
    )
    _swap_checks(forward=True)
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    _swap_checks(forward=False)
    op.drop_column("storage_locations", "holds_damaged")
    op.drop_column("stock_quants", "negative_limit")
    op.drop_column("stock_quants", "reserved_quantity")
    op.drop_constraint(
        op.f("fk_stock_operations_organization_id_adjustment_id_stock_adjustments"),
        "stock_operations",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("uq_stock_operations_organization_id_adjustment_id"),
        "stock_operations",
        type_="unique",
    )
    op.drop_column("stock_operations", "adjustment_id")
    op.drop_constraint(
        op.f("fk_stock_moves_organization_id_reservation_id_stock_reservations"),
        "stock_moves",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_stock_moves_organization_id_reservation_id"), table_name="stock_moves")
    op.drop_column("stock_moves", "cost_variance")
    op.drop_column("stock_moves", "reservation_id")
    op.drop_table("stock_adjustment_lines")
    op.drop_index(
        op.f("ix_stock_reservations_organization_id_source_type_source_id"),
        table_name="stock_reservations",
    )
    op.drop_index(
        op.f("ix_stock_reservations_organization_id_product_id"), table_name="stock_reservations"
    )
    op.drop_index(
        op.f("ix_stock_reservations_organization_id_location_id"), table_name="stock_reservations"
    )
    op.drop_table("stock_reservations")
    op.drop_index(
        op.f("ix_stock_adjustments_organization_id_warehouse_id"), table_name="stock_adjustments"
    )
    op.drop_table("stock_adjustments")
    op.drop_index(
        "uq_negative_stock_exceptions_open",
        table_name="negative_stock_exceptions",
        postgresql_nulls_not_distinct=True,
        postgresql_where=sa.text("status IN ('pending', 'approved')"),
    )
    op.drop_table("negative_stock_exceptions")
    op.drop_table("inventory_count_lines")
    op.drop_table("reorder_rules")
    op.drop_index(
        "uq_inventory_counts_one_open",
        table_name="inventory_counts",
        postgresql_where=sa.text("status = 'open'"),
    )
    op.drop_index(
        op.f("ix_inventory_counts_organization_id_warehouse_id"), table_name="inventory_counts"
    )
    op.drop_table("inventory_counts")
