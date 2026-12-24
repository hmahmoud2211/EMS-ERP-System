"""add warehouses and stock

Revision ID: 539e564a8e0e
Revises: ec14c0e93b43
Create Date: 2026-12-24 08:14:39.839577+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "539e564a8e0e"
down_revision: str | Sequence[str] | None = "ec14c0e93b43"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "inventory.warehouses.manage": (
        "Set up warehouses and their bins",
        "إعداد المخازن ومواقع التخزين فيها",
    ),
    "inventory.moves.create": (
        "Receive, issue, transfer, and return stock",
        "استلام المخزون وصرفه وتحويله وإرجاعه",
    ),
    "inventory.valuation.view": ("View what stock cost", "عرض تكلفة المخزون"),
}
_SENSITIVE = frozenset({"inventory.valuation.view"})
_COSTS = ("inventory.valuation.view",)
_MOVES = ("inventory.moves.create",)
_ALL = tuple(_PERMISSIONS)
# As in the role matrix (PERMISSIONS §6.4): a star there is the sight of costs.
_GRANTS = (
    ("super_admin", "all", _ALL),
    ("ceo", "all", _COSTS),
    ("auditor", "all", _COSTS),
    ("general_manager", "organization", _COSTS),
    ("finance_manager", "organization", _COSTS),
    ("accountant", "organization", _COSTS),
    ("warehouse_manager", "branch", _ALL),
    ("warehouse_keeper", "branch", _MOVES),
)
# Only ever added to (`refuse_change` came with the audit trail).
_LEDGER = ("stock_operations", "stock_moves")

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


def _guard_ledger() -> None:
    for table in _LEDGER:
        op.execute(
            f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table}"
            " FOR EACH ROW EXECUTE FUNCTION refuse_change()"
        )
        op.execute(
            f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {table}"
            " FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
        )


def upgrade() -> None:
    op.create_table(
        "warehouses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("address", sa.String(length=300), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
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
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_warehouses_status")),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_warehouses_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_warehouses_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name=op.f("fk_warehouses_organization_id_branch_id_branches"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_warehouses_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_warehouses_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_warehouses")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_warehouses_organization_id_code")
        ),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_warehouses_organization_id_id")),
    )
    op.create_index(
        op.f("ix_warehouses_organization_id_branch_id"),
        "warehouses",
        ["organization_id", "branch_id"],
        unique=False,
    )
    op.create_table(
        "lots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=100), nullable=False),
        sa.Column("expires_on", sa.Date(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_lots_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_lots_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_lots_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_lots_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lots")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_lots_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id",
            "product_id",
            "number",
            name=op.f("uq_lots_organization_id_product_id_number"),
        ),
    )
    op.create_table(
        "product_costs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column(
            "quantity", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False
        ),
        sa.Column("value", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False),
        sa.Column("average_cost", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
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
            "average_cost >= 0", name=op.f("ck_product_costs_average_never_negative")
        ),
        sa.CheckConstraint(
            "quantity > 0 OR value = 0", name=op.f("ck_product_costs_nothing_is_worth_nothing")
        ),
        sa.CheckConstraint("quantity >= 0", name=op.f("ck_product_costs_quantity_never_negative")),
        sa.CheckConstraint("value >= 0", name=op.f("ck_product_costs_value_never_negative")),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_product_costs_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_product_costs_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_product_costs_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product_costs")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_product_costs_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "product_id",
            name=op.f("uq_product_costs_organization_id_product_id"),
        ),
    )
    op.create_table(
        "serial_numbers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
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
        sa.CheckConstraint(
            "status IN ('in_stock', 'issued')", name=op.f("ck_serial_numbers_status")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_serial_numbers_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_serial_numbers_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_serial_numbers_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_serial_numbers_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_serial_numbers")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_serial_numbers_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "product_id",
            "number",
            name=op.f("uq_serial_numbers_organization_id_product_id_number"),
        ),
    )
    op.create_table(
        "stock_operations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("warehouse_id", sa.Uuid(), nullable=False),
        sa.Column("to_warehouse_id", sa.Uuid(), nullable=True),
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
        sa.CheckConstraint(
            "(to_warehouse_id IS NOT NULL) = (kind = 'transfer')",
            name=op.f("ck_stock_operations_transfer_has_two_ends"),
        ),
        sa.CheckConstraint(
            "kind IN ('receipt', 'issue', 'transfer', 'return')",
            name=op.f("ck_stock_operations_kind"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_stock_operations_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "to_warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_stock_operations_organization_id_to_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_stock_operations_organization_id_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_operations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_stock_operations_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_operations")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_operations_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_stock_operations_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_stock_operations_organization_id_created_at"),
        "stock_operations",
        ["organization_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_operations_organization_id_to_warehouse_id"),
        "stock_operations",
        ["organization_id", "to_warehouse_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_operations_organization_id_warehouse_id"),
        "stock_operations",
        ["organization_id", "warehouse_id"],
        unique=False,
    )
    op.create_table(
        "storage_locations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("warehouse_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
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
            "status IN ('active', 'inactive')", name=op.f("ck_storage_locations_status")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_storage_locations_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_storage_locations_organization_id_warehouse_id_warehouses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_storage_locations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_storage_locations_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_storage_locations")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_storage_locations_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "warehouse_id",
            "code",
            name=op.f("uq_storage_locations_organization_id_warehouse_id_code"),
        ),
    )
    op.create_table(
        "stock_moves",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("operation_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("lot_id", sa.Uuid(), nullable=True),
        sa.Column("serial_id", sa.Uuid(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("from_location_id", sa.Uuid(), nullable=True),
        sa.Column("to_location_id", sa.Uuid(), nullable=True),
        sa.Column("returned_move_id", sa.Uuid(), nullable=True),
        sa.Column("unit_cost", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("value", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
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
        sa.CheckConstraint(
            "(from_location_id IS NOT NULL) = (kind IN ('issue', 'transfer'))",
            name=op.f("ck_stock_moves_leaves"),
        ),
        sa.CheckConstraint(
            "(returned_move_id IS NOT NULL) = (kind = 'return')",
            name=op.f("ck_stock_moves_returns_an_issue"),
        ),
        sa.CheckConstraint(
            "(to_location_id IS NOT NULL) = (kind IN ('receipt', 'transfer', 'return'))",
            name=op.f("ck_stock_moves_arrives"),
        ),
        sa.CheckConstraint(
            "kind IN ('receipt', 'issue', 'transfer', 'return')", name=op.f("ck_stock_moves_kind")
        ),
        sa.CheckConstraint(
            "from_location_id <> to_location_id", name=op.f("ck_stock_moves_goes_somewhere")
        ),
        sa.CheckConstraint("position > 0", name=op.f("ck_stock_moves_position_positive")),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_stock_moves_quantity_positive")),
        sa.CheckConstraint(
            "serial_id IS NULL OR quantity = 1", name=op.f("ck_stock_moves_serial_is_one")
        ),
        sa.CheckConstraint(
            "unit_cost >= 0 AND value >= 0", name=op.f("ck_stock_moves_cost_never_negative")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_stock_moves_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_stock_moves_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "from_location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name="fk_stock_moves_from_location",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lot_id"],
            ["lots.organization_id", "lots.id"],
            name=op.f("fk_stock_moves_organization_id_lot_id_lots"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "operation_id"],
            ["stock_operations.organization_id", "stock_operations.id"],
            name=op.f("fk_stock_moves_organization_id_operation_id_stock_operations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_stock_moves_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "returned_move_id"],
            ["stock_moves.organization_id", "stock_moves.id"],
            name=op.f("fk_stock_moves_organization_id_returned_move_id_stock_moves"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "serial_id"],
            ["serial_numbers.organization_id", "serial_numbers.id"],
            name=op.f("fk_stock_moves_organization_id_serial_id_serial_numbers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "to_location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name="fk_stock_moves_to_location",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_moves_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_stock_moves_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_moves")),
        sa.UniqueConstraint(
            "operation_id", "position", name=op.f("uq_stock_moves_operation_id_position")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_moves_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_created_at"),
        "stock_moves",
        ["organization_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_from_location_id"),
        "stock_moves",
        ["organization_id", "from_location_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_lot_id"),
        "stock_moves",
        ["organization_id", "lot_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_product_id_created_at"),
        "stock_moves",
        ["organization_id", "product_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_returned_move_id"),
        "stock_moves",
        ["organization_id", "returned_move_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_serial_id"),
        "stock_moves",
        ["organization_id", "serial_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_moves_organization_id_to_location_id"),
        "stock_moves",
        ["organization_id", "to_location_id"],
        unique=False,
    )
    op.create_table(
        "stock_quants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=False),
        sa.Column("lot_id", sa.Uuid(), nullable=True),
        sa.Column("serial_id", sa.Uuid(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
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
        sa.CheckConstraint("quantity >= 0", name=op.f("ck_stock_quants_never_negative")),
        sa.CheckConstraint(
            "serial_id IS NULL OR quantity <= 1", name=op.f("ck_stock_quants_serial_is_one")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name=op.f("fk_stock_quants_organization_id_location_id_storage_locations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lot_id"],
            ["lots.organization_id", "lots.id"],
            name=op.f("fk_stock_quants_organization_id_lot_id_lots"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_stock_quants_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "serial_id"],
            ["serial_numbers.organization_id", "serial_numbers.id"],
            name=op.f("fk_stock_quants_organization_id_serial_id_serial_numbers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_quants_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_quants")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_quants_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "product_id",
            "location_id",
            "lot_id",
            "serial_id",
            name="uq_stock_quants_place",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index(
        op.f("ix_stock_quants_organization_id_location_id"),
        "stock_quants",
        ["organization_id", "location_id"],
        unique=False,
    )
    op.create_index(
        "uq_stock_quants_serial_in_one_place",
        "stock_quants",
        ["serial_id"],
        unique=True,
        postgresql_where=sa.text("quantity > 0"),
    )
    _guard_ledger()
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_index(
        "uq_stock_quants_serial_in_one_place",
        table_name="stock_quants",
        postgresql_where=sa.text("quantity > 0"),
    )
    op.drop_index(op.f("ix_stock_quants_organization_id_location_id"), table_name="stock_quants")
    op.drop_table("stock_quants")
    op.drop_index(op.f("ix_stock_moves_organization_id_to_location_id"), table_name="stock_moves")
    op.drop_index(op.f("ix_stock_moves_organization_id_serial_id"), table_name="stock_moves")
    op.drop_index(op.f("ix_stock_moves_organization_id_returned_move_id"), table_name="stock_moves")
    op.drop_index(
        op.f("ix_stock_moves_organization_id_product_id_created_at"), table_name="stock_moves"
    )
    op.drop_index(op.f("ix_stock_moves_organization_id_lot_id"), table_name="stock_moves")
    op.drop_index(op.f("ix_stock_moves_organization_id_from_location_id"), table_name="stock_moves")
    op.drop_index(op.f("ix_stock_moves_organization_id_created_at"), table_name="stock_moves")
    op.drop_table("stock_moves")
    op.drop_table("storage_locations")
    op.drop_index(
        op.f("ix_stock_operations_organization_id_warehouse_id"), table_name="stock_operations"
    )
    op.drop_index(
        op.f("ix_stock_operations_organization_id_to_warehouse_id"), table_name="stock_operations"
    )
    op.drop_index(
        op.f("ix_stock_operations_organization_id_created_at"), table_name="stock_operations"
    )
    op.drop_table("stock_operations")
    op.drop_table("serial_numbers")
    op.drop_table("product_costs")
    op.drop_table("lots")
    op.drop_index(op.f("ix_warehouses_organization_id_branch_id"), table_name="warehouses")
    op.drop_table("warehouses")
