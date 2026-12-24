"""add goods receipts

Revision ID: 85b20f31b70d
Revises: 41cd83ac5ccf
Create Date: 2026-12-24 16:44:58.535991+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "85b20f31b70d"
down_revision: str | Sequence[str] | None = "41cd83ac5ccf"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later
# changes to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "procurement.receipts.create": (
        "Write down what suppliers deliver, and what goes back to them",
        "تسجيل ما يسلّمه الموردون وما يُرجع إليهم",
    ),
    "procurement.inspections.record": (
        "Accept or reject what suppliers deliver",
        "قبول ما يسلّمه الموردون أو رفضه",
    ),
}
_ALL = tuple(_PERMISSIONS)
_RECEIVE, _ = _ALL
# As in the role matrix (PERMISSIONS §6.4, D-170).
_GRANTS = (
    ("super_admin", "all", _ALL),
    ("procurement_manager", "organization", _ALL),
    ("warehouse_manager", "branch", _ALL),
    ("warehouse_keeper", "branch", (_RECEIVE,)),
)
_WITH_SUPPLIER = "'sent', 'partially_received', 'received', 'closed'"
_SETTLED = f"'approved', {_WITH_SUPPLIER}"
_MOVES = "'receipt', 'issue', 'transfer', 'return', 'adjustment'"
_ORDERS = "'draft', 'in_review', 'returned', 'rejected', 'approved', 'sent', 'cancelled'"
# The rules of the existing tables that change: (table, name, before, after). None is no rule.
_CHECKS = (
    (
        "serial_numbers",
        "status",
        "status IN ('in_stock', 'issued', 'scrapped')",
        "status IN ('in_stock', 'issued', 'scrapped', 'sent_back')",
    ),
    (
        "stock_operations",
        "kind",
        f"kind IN ({_MOVES})",
        f"kind IN ({_MOVES}, 'supplier_return')",
    ),
    (
        "stock_operations",
        "source_whole",
        None,
        "(source_type IS NULL) = (source_id IS NULL)",
    ),
    (
        "stock_operations",
        "goes_back_for_something",
        None,
        "kind <> 'supplier_return' OR source_id IS NOT NULL",
    ),
    ("stock_moves", "kind", f"kind IN ({_MOVES})", f"kind IN ({_MOVES}, 'supplier_return')"),
    (
        "stock_moves",
        "leaves",
        "kind = 'adjustment'"
        " OR (from_location_id IS NOT NULL) = (kind IN ('issue', 'transfer'))",
        "kind = 'adjustment' OR (from_location_id IS NOT NULL)"
        " = (kind IN ('issue', 'transfer', 'supplier_return'))",
    ),
    (
        "purchase_orders",
        "status",
        f"status IN ({_ORDERS})",
        f"status IN ({_ORDERS}, 'partially_received', 'received', 'closed')",
    ),
    (
        "purchase_orders",
        "approved_by_somebody",
        "(approved_at IS NULL) = (approved_by_id IS NULL)"
        " AND (status NOT IN ('approved', 'sent') OR approved_at IS NOT NULL)"
        " AND (status IN ('approved', 'sent', 'cancelled') OR approved_at IS NULL)",
        "(approved_at IS NULL) = (approved_by_id IS NULL)"
        f" AND (status NOT IN ({_SETTLED}) OR approved_at IS NOT NULL)"
        f" AND (status IN ({_SETTLED}, 'cancelled') OR approved_at IS NULL)",
    ),
    (
        "purchase_orders",
        "sent_has_time",
        "(status <> 'sent' OR sent_at IS NOT NULL)"
        " AND (status IN ('sent', 'cancelled') OR sent_at IS NULL)",
        f"(status NOT IN ({_WITH_SUPPLIER}) OR sent_at IS NOT NULL)"
        f" AND (status IN ({_WITH_SUPPLIER}, 'cancelled') OR sent_at IS NULL)",
    ),
    (
        "purchase_orders",
        "commits_what_was_approved",
        "(status NOT IN ('approved', 'sent')"
        " OR (committed_total IS NOT NULL AND committed_total = total))"
        " AND (status <> 'cancelled' OR committed_total IS NULL)",
        "(status NOT IN ('approved', 'sent')"
        " OR (committed_total IS NOT NULL AND committed_total = total))"
        " AND (status <> 'partially_received'"
        " OR (committed_total IS NOT NULL AND committed_total BETWEEN 0 AND total))"
        " AND (status NOT IN ('received', 'closed', 'cancelled') OR committed_total IS NULL)",
    ),
    (
        "purchase_orders",
        "closed_has_a_reason",
        None,
        "(status = 'closed') = (closed_at IS NOT NULL)"
        " AND (closed_at IS NULL) = (close_reason IS NULL)",
    ),
    (
        "purchase_order_lines",
        "received_was_ordered",
        None,
        "received_quantity BETWEEN 0 AND quantity",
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
        module_id, resource, action = code.split(".")
        rows.append(
            {
                "id": ids[code],
                "code": code,
                "module_id": module_id,
                "resource": resource,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": False,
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
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table(
        "goods_receipts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("purchase_order_id", sa.Uuid(), nullable=False),
        sa.Column("warehouse_id", sa.Uuid(), nullable=True),
        sa.Column("received_on", sa.Date(), nullable=False),
        sa.Column("received_by_id", sa.Uuid(), nullable=False),
        sa.Column("delivery_note", sa.String(length=100), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("exchange_rate", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("stock_operation_id", sa.Uuid(), nullable=True),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(delivery_note, ''))",
                persisted=True,
            ),
            nullable=False,
        ),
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
        sa.CheckConstraint("exchange_rate > 0", name=op.f("ck_goods_receipts_rate_positive")),
        sa.CheckConstraint(
            "stock_operation_id IS NULL OR warehouse_id IS NOT NULL",
            name=op.f("ck_goods_receipts_stock_is_somewhere"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_goods_receipts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "purchase_order_id"],
            ["purchase_orders.organization_id", "purchase_orders.id"],
            name=op.f("fk_goods_receipts_organization_id_purchase_order_id_purchase_orders"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "stock_operation_id"],
            ["stock_operations.organization_id", "stock_operations.id"],
            name=op.f("fk_goods_receipts_organization_id_stock_operation_id_stock_operations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_goods_receipts_organization_id_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_goods_receipts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["received_by_id"], ["users.id"], name=op.f("fk_goods_receipts_received_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_goods_receipts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_goods_receipts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_goods_receipts_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_goods_receipts_organization_id_number")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "stock_operation_id",
            name=op.f("uq_goods_receipts_organization_id_stock_operation_id"),
        ),
    )
    op.create_index(
        op.f("ix_goods_receipts_organization_id_purchase_order_id"),
        "goods_receipts",
        ["organization_id", "purchase_order_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_goods_receipts_organization_id_received_on"),
        "goods_receipts",
        ["organization_id", "received_on"],
        unique=False,
    )
    op.create_index(
        op.f("ix_goods_receipts_organization_id_warehouse_id"),
        "goods_receipts",
        ["organization_id", "warehouse_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_goods_receipts_search_text"),
        "goods_receipts",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "goods_receipt_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("goods_receipt_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("purchase_order_line_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=True),
        sa.Column("lot_number", sa.String(length=100), nullable=True),
        sa.Column(
            "serial_numbers",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("unit_cost", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column(
            "accepted_quantity",
            sa.Numeric(precision=18, scale=4),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "rejected_quantity",
            sa.Numeric(precision=18, scale=4),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "returned_quantity",
            sa.Numeric(precision=18, scale=4),
            server_default="0",
            nullable=False,
        ),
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
            "accepted_quantity >= 0 AND rejected_quantity >= 0 AND accepted_quantity + rejected_quantity <= quantity",
            name=op.f("ck_goods_receipt_lines_inspected_came"),
        ),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_goods_receipt_lines_quantity_positive")),
        sa.CheckConstraint(
            "rejected_quantity <= returned_quantity",
            name=op.f("ck_goods_receipt_lines_rejected_went_back"),
        ),
        sa.CheckConstraint(
            "returned_quantity BETWEEN 0 AND quantity",
            name=op.f("ck_goods_receipt_lines_returned_came"),
        ),
        sa.CheckConstraint(
            "unit_cost >= 0", name=op.f("ck_goods_receipt_lines_cost_never_negative")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "goods_receipt_id"],
            ["goods_receipts.organization_id", "goods_receipts.id"],
            name=op.f("fk_goods_receipt_lines_organization_id_goods_receipt_id_goods_receipts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name=op.f("fk_goods_receipt_lines_organization_id_location_id_storage_locations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "purchase_order_line_id"],
            ["purchase_order_lines.organization_id", "purchase_order_lines.id"],
            name="fk_goods_receipt_lines_order_line",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_goods_receipt_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_goods_receipt_lines")),
        sa.UniqueConstraint(
            "goods_receipt_id",
            "position",
            name=op.f("uq_goods_receipt_lines_goods_receipt_id_position"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_goods_receipt_lines_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_goods_receipt_lines_organization_id_purchase_order_line_id"),
        "goods_receipt_lines",
        ["organization_id", "purchase_order_line_id"],
        unique=False,
    )
    op.create_table(
        "quality_inspections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("goods_receipt_id", sa.Uuid(), nullable=False),
        sa.Column("inspected_on", sa.Date(), nullable=False),
        sa.Column("inspected_by_id", sa.Uuid(), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_quality_inspections_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["inspected_by_id"],
            ["users.id"],
            name=op.f("fk_quality_inspections_inspected_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "goods_receipt_id"],
            ["goods_receipts.organization_id", "goods_receipts.id"],
            name=op.f("fk_quality_inspections_organization_id_goods_receipt_id_goods_receipts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_quality_inspections_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_quality_inspections_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quality_inspections")),
        sa.UniqueConstraint(
            "organization_id",
            "goods_receipt_id",
            "id",
            name=op.f("uq_quality_inspections_organization_id_goods_receipt_id_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_quality_inspections_organization_id_id")
        ),
    )
    op.create_table(
        "purchase_returns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("goods_receipt_id", sa.Uuid(), nullable=False),
        sa.Column("quality_inspection_id", sa.Uuid(), nullable=True),
        sa.Column("returned_on", sa.Date(), nullable=False),
        sa.Column("returned_by_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=20), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("warehouse_id", sa.Uuid(), nullable=True),
        sa.Column("stock_operation_id", sa.Uuid(), nullable=True),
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
            "(quality_inspection_id IS NOT NULL) = (reason = 'rejected')",
            name=op.f("ck_purchase_returns_rejected_by_an_inspection"),
        ),
        sa.CheckConstraint(
            "reason IN ('rejected', 'damaged', 'wrong_item', 'not_needed', 'correction')",
            name=op.f("ck_purchase_returns_reason"),
        ),
        sa.CheckConstraint(
            "stock_operation_id IS NULL OR warehouse_id IS NOT NULL",
            name=op.f("ck_purchase_returns_stock_is_somewhere"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_purchase_returns_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "goods_receipt_id"],
            ["goods_receipts.organization_id", "goods_receipts.id"],
            name=op.f("fk_purchase_returns_organization_id_goods_receipt_id_goods_receipts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "quality_inspection_id"],
            ["quality_inspections.organization_id", "quality_inspections.id"],
            name="fk_purchase_returns_inspection",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "stock_operation_id"],
            ["stock_operations.organization_id", "stock_operations.id"],
            name=op.f("fk_purchase_returns_organization_id_stock_operation_id_stock_operations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name=op.f("fk_purchase_returns_organization_id_warehouse_id_warehouses"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_purchase_returns_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["returned_by_id"], ["users.id"], name=op.f("fk_purchase_returns_returned_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_purchase_returns_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase_returns")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_purchase_returns_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_purchase_returns_organization_id_number")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "quality_inspection_id",
            name=op.f("uq_purchase_returns_organization_id_quality_inspection_id"),
        ),
        sa.UniqueConstraint(
            "organization_id",
            "stock_operation_id",
            name=op.f("uq_purchase_returns_organization_id_stock_operation_id"),
        ),
    )
    op.create_index(
        op.f("ix_purchase_returns_organization_id_goods_receipt_id"),
        "purchase_returns",
        ["organization_id", "goods_receipt_id"],
        unique=False,
    )
    op.create_table(
        "quality_inspection_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("quality_inspection_id", sa.Uuid(), nullable=False),
        sa.Column("goods_receipt_line_id", sa.Uuid(), nullable=False),
        sa.Column("accepted_quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("rejected_quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("finding", sa.String(length=500), nullable=True),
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
            "accepted_quantity >= 0 AND rejected_quantity >= 0 AND accepted_quantity + rejected_quantity > 0",
            name=op.f("ck_quality_inspection_lines_inspects_something"),
        ),
        sa.CheckConstraint(
            "rejected_quantity = 0 OR finding IS NOT NULL",
            name=op.f("ck_quality_inspection_lines_rejection_has_a_finding"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "goods_receipt_line_id"],
            ["goods_receipt_lines.organization_id", "goods_receipt_lines.id"],
            name="fk_quality_inspection_lines_receipt_line",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "quality_inspection_id"],
            ["quality_inspections.organization_id", "quality_inspections.id"],
            name="fk_quality_inspection_lines_inspection",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_quality_inspection_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quality_inspection_lines")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_quality_inspection_lines_organization_id_id")
        ),
        sa.UniqueConstraint(
            "quality_inspection_id",
            "goods_receipt_line_id",
            name="uq_quality_inspection_lines_receipt_line",
        ),
    )
    op.create_table(
        "purchase_return_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("purchase_return_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("goods_receipt_line_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("location_id", sa.Uuid(), nullable=True),
        sa.Column(
            "serial_numbers",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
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
        sa.CheckConstraint("quantity > 0", name=op.f("ck_purchase_return_lines_quantity_positive")),
        sa.ForeignKeyConstraint(
            ["organization_id", "goods_receipt_line_id"],
            ["goods_receipt_lines.organization_id", "goods_receipt_lines.id"],
            name="fk_purchase_return_lines_receipt_line",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "location_id"],
            ["storage_locations.organization_id", "storage_locations.id"],
            name=op.f("fk_purchase_return_lines_organization_id_location_id_storage_locations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "purchase_return_id"],
            ["purchase_returns.organization_id", "purchase_returns.id"],
            name=op.f(
                "fk_purchase_return_lines_organization_id_purchase_return_id_purchase_returns"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_purchase_return_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase_return_lines")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_purchase_return_lines_organization_id_id")
        ),
        sa.UniqueConstraint(
            "purchase_return_id",
            "position",
            name=op.f("uq_purchase_return_lines_purchase_return_id_position"),
        ),
    )
    op.create_index(
        op.f("ix_purchase_return_lines_organization_id_goods_receipt_line_id"),
        "purchase_return_lines",
        ["organization_id", "goods_receipt_line_id"],
        unique=False,
    )
    op.add_column(
        "purchase_order_lines",
        sa.Column(
            "received_quantity",
            sa.Numeric(precision=18, scale=4),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "purchase_orders", sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "purchase_orders", sa.Column("close_reason", sa.String(length=500), nullable=True)
    )
    op.add_column(
        "stock_operations", sa.Column("source_type", sa.String(length=100), nullable=True)
    )
    op.add_column("stock_operations", sa.Column("source_id", sa.Uuid(), nullable=True))
    op.create_index(
        op.f("ix_stock_operations_organization_id_source_id"),
        "stock_operations",
        ["organization_id", "source_id"],
        unique=False,
    )
    # ### end Alembic commands ###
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
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(
        op.f("ix_stock_operations_organization_id_source_id"), table_name="stock_operations"
    )
    op.drop_column("stock_operations", "source_id")
    op.drop_column("stock_operations", "source_type")
    op.drop_column("purchase_orders", "close_reason")
    op.drop_column("purchase_orders", "closed_at")
    op.drop_column("purchase_order_lines", "received_quantity")
    op.drop_index(
        op.f("ix_purchase_return_lines_organization_id_goods_receipt_line_id"),
        table_name="purchase_return_lines",
    )
    op.drop_table("purchase_return_lines")
    op.drop_table("quality_inspection_lines")
    op.drop_index(
        op.f("ix_purchase_returns_organization_id_goods_receipt_id"), table_name="purchase_returns"
    )
    op.drop_table("purchase_returns")
    op.drop_table("quality_inspections")
    op.drop_index(
        op.f("ix_goods_receipt_lines_organization_id_purchase_order_line_id"),
        table_name="goods_receipt_lines",
    )
    op.drop_table("goods_receipt_lines")
    op.drop_index(
        op.f("ix_goods_receipts_search_text"),
        table_name="goods_receipts",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(
        op.f("ix_goods_receipts_organization_id_warehouse_id"), table_name="goods_receipts"
    )
    op.drop_index(
        op.f("ix_goods_receipts_organization_id_received_on"), table_name="goods_receipts"
    )
    op.drop_index(
        op.f("ix_goods_receipts_organization_id_purchase_order_id"), table_name="goods_receipts"
    )
    op.drop_table("goods_receipts")
    # ### end Alembic commands ###
