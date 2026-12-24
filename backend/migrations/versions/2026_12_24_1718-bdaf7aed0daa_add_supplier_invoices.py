"""add supplier invoices

Revision ID: bdaf7aed0daa
Revises: 85b20f31b70d
Create Date: 2026-12-24 17:18:56.450325+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "bdaf7aed0daa"
down_revision: str | Sequence[str] | None = "85b20f31b70d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later
# changes to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "procurement.supplier_invoices.view": (
        "View suppliers' invoices and what bringing goods in cost",
        "عرض فواتير الموردين وتكاليف جلب البضاعة",
    ),
    "procurement.supplier_invoices.manage": (
        "Enter suppliers' invoices, and spread their charges over the goods",
        "إدخال فواتير الموردين وتوزيع مصروفاتها على البضاعة",
    ),
    "procurement.match_exceptions.approve": (
        "Decide on suppliers' invoices that don't match, and set how far they may differ",
        "البتّ في فواتير الموردين غير المطابقة، وتحديد الفرق المسموح به",
    ),
}
_ALL = tuple(_PERMISSIONS)
_VIEW, _MANAGE, _DECIDE = _ALL
_SENSITIVE = {_VIEW, _DECIDE}
# As in the role matrix (PERMISSIONS §6.4, D-171).
_GRANTS = (
    ("super_admin", "all", _ALL),
    ("ceo", "all", (_VIEW,)),
    ("auditor", "all", (_VIEW,)),
    ("general_manager", "organization", (_VIEW,)),
    ("procurement_manager", "organization", _ALL),
    ("purchasing_officer", "organization", (_VIEW, _MANAGE)),
    ("finance_manager", "organization", (_VIEW, _DECIDE)),
    ("accountant", "organization", (_VIEW,)),
)
# Only ever added to (`refuse_change` came with the audit trail).
_LEDGER = "stock_revaluations"


def _order_checks(*, billed: bool) -> dict[str, str]:
    """The rules of `purchase_orders`, with and without the status `billed`."""
    came = "'received', 'billed'" if billed else "'received'"
    with_supplier = f"'sent', 'partially_received', {came}, 'closed'"
    settled = f"'approved', {with_supplier}"
    return {
        "status": "status IN ('draft', 'in_review', 'returned', 'rejected', 'cancelled',"
        f" {settled})",
        "approved_by_somebody": "(approved_at IS NULL) = (approved_by_id IS NULL)"
        f" AND (status NOT IN ({settled}) OR approved_at IS NOT NULL)"
        f" AND (status IN ({settled}, 'cancelled') OR approved_at IS NULL)",
        "sent_has_time": f"(status NOT IN ({with_supplier}) OR sent_at IS NOT NULL)"
        f" AND (status IN ({with_supplier}, 'cancelled') OR sent_at IS NULL)",
        "commits_what_was_approved": "(status NOT IN ('approved', 'sent')"
        " OR (committed_total IS NOT NULL AND committed_total = total))"
        " AND (status <> 'partially_received'"
        " OR (committed_total IS NOT NULL AND committed_total BETWEEN 0 AND total))"
        f" AND (status NOT IN ({came}, 'closed', 'cancelled') OR committed_total IS NULL)",
    }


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


def _swap_checks(*, billed: bool) -> None:
    for name, rule in _order_checks(billed=billed).items():
        op.drop_constraint(op.f(f"ck_purchase_orders_{name}"), "purchase_orders", type_="check")
        op.create_check_constraint(op.f(f"ck_purchase_orders_{name}"), "purchase_orders", rule)


def _protect_ledger() -> None:
    op.execute(
        f"CREATE TRIGGER {_LEDGER}_append_only BEFORE UPDATE OR DELETE ON {_LEDGER}"
        " FOR EACH ROW EXECUTE FUNCTION refuse_change()"
    )
    op.execute(
        f"CREATE TRIGGER {_LEDGER}_no_truncate BEFORE TRUNCATE ON {_LEDGER}"
        " FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
    )


def upgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table(
        "procurement_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column(
            "quantity_tolerance_percent",
            sa.Numeric(precision=5, scale=2),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "price_tolerance_percent",
            sa.Numeric(precision=5, scale=2),
            server_default="0",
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
        sa.CheckConstraint(
            "quantity_tolerance_percent BETWEEN 0 AND 100 AND price_tolerance_percent BETWEEN 0 AND 100",
            name=op.f("ck_procurement_settings_percents_in_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_procurement_settings_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_procurement_settings_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_procurement_settings_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_procurement_settings")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_procurement_settings_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", name=op.f("uq_procurement_settings_organization_id")
        ),
    )
    op.create_table(
        "stock_revaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("value", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("variance", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column("source_type", sa.String(length=100), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("reverses_id", sa.Uuid(), nullable=True),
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
            "CASE WHEN reverses_id IS NULL THEN value >= 0 AND variance >= 0 ELSE value <= 0 END",
            name=op.f("ck_stock_revaluations_goes_up_unless_taken_back"),
        ),
        sa.CheckConstraint(
            "quantity > 0 OR value = 0", name=op.f("ck_stock_revaluations_nothing_carries_nothing")
        ),
        sa.CheckConstraint(
            "quantity >= 0", name=op.f("ck_stock_revaluations_quantity_never_negative")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_stock_revaluations_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_stock_revaluations_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_stock_revaluations_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "reverses_id"],
            ["stock_revaluations.organization_id", "stock_revaluations.id"],
            name=op.f("fk_stock_revaluations_organization_id_reverses_id_stock_revaluations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stock_revaluations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_stock_revaluations_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_revaluations")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stock_revaluations_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "reverses_id",
            name=op.f("uq_stock_revaluations_organization_id_reverses_id"),
        ),
    )
    op.create_index(
        op.f("ix_stock_revaluations_organization_id_product_id"),
        "stock_revaluations",
        ["organization_id", "product_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_revaluations_organization_id_source_id"),
        "stock_revaluations",
        ["organization_id", "source_id"],
        unique=False,
    )
    op.create_table(
        "supplier_invoices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_invoice_no", sa.String(length=100), nullable=False),
        sa.Column(
            "number_key",
            sa.Text(),
            sa.Computed("replace(normalize_search(supplier_invoice_no), ' ', '')", persisted=True),
            nullable=False,
        ),
        sa.Column("purchase_order_id", sa.Uuid(), nullable=True),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column("lines_total", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("tax_total", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("rounding", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("total", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "problems", postgresql.JSONB(astext_type=sa.Text()), server_default="[]", nullable=False
        ),
        sa.Column("entered_by_id", sa.Uuid(), nullable=False),
        sa.Column("decided_by_id", sa.Uuid(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.String(length=500), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_reason", sa.String(length=500), nullable=True),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(supplier_invoice_no, ''))",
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
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(decided_by_id IS NULL) = (decided_at IS NULL) AND (status NOT IN ('approved', 'rejected') OR decided_by_id IS NOT NULL) AND (status NOT IN ('matched', 'exception') OR decided_by_id IS NULL)",
            name=op.f("ck_supplier_invoices_decided_by_somebody"),
        ),
        sa.CheckConstraint(
            "(status <> 'exception' OR problems <> '[]') AND (status <> 'matched' OR problems = '[]')",
            name=op.f("ck_supplier_invoices_exception_has_problems"),
        ),
        sa.CheckConstraint(
            "(status = 'cancelled') = (cancelled_at IS NOT NULL) AND (cancelled_at IS NULL) = (cancel_reason IS NULL)",
            name=op.f("ck_supplier_invoices_cancelled_has_a_reason"),
        ),
        sa.CheckConstraint(
            "number_key <> ''", name=op.f("ck_supplier_invoices_number_says_something")
        ),
        sa.CheckConstraint(
            "status IN ('matched', 'exception', 'approved', 'rejected', 'cancelled')",
            name=op.f("ck_supplier_invoices_status"),
        ),
        sa.CheckConstraint(
            "decided_by_id <> entered_by_id", name=op.f("ck_supplier_invoices_decided_by_another")
        ),
        sa.CheckConstraint(
            "due_date >= invoice_date", name=op.f("ck_supplier_invoices_due_after_its_date")
        ),
        sa.CheckConstraint(
            "lines_total >= 0 AND tax_total >= 0 AND total >= 0",
            name=op.f("ck_supplier_invoices_never_negative"),
        ),
        sa.CheckConstraint(
            "total = lines_total + tax_total + rounding",
            name=op.f("ck_supplier_invoices_total_adds_up"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_supplier_invoices_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_supplier_invoices_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_id"], ["users.id"], name=op.f("fk_supplier_invoices_decided_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["entered_by_id"], ["users.id"], name=op.f("fk_supplier_invoices_entered_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "purchase_order_id"],
            ["purchase_orders.organization_id", "purchase_orders.id"],
            name=op.f("fk_supplier_invoices_organization_id_purchase_order_id_purchase_orders"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name=op.f("fk_supplier_invoices_organization_id_supplier_id_suppliers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_invoices_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_supplier_invoices_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_invoices")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_invoices_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_supplier_invoices_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_supplier_invoices_organization_id_invoice_date"),
        "supplier_invoices",
        ["organization_id", "invoice_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_supplier_invoices_organization_id_purchase_order_id"),
        "supplier_invoices",
        ["organization_id", "purchase_order_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_supplier_invoices_organization_id_status"),
        "supplier_invoices",
        ["organization_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_supplier_invoices_search_text"),
        "supplier_invoices",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_index(
        "uq_supplier_invoices_supplier_number",
        "supplier_invoices",
        ["organization_id", "supplier_id", "number_key"],
        unique=True,
        postgresql_where=sa.text("status <> 'cancelled'"),
    )
    op.create_table(
        "landed_costs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_invoice_id", sa.Uuid(), nullable=False),
        sa.Column("basis", sa.String(length=20), nullable=False),
        sa.Column("exchange_rate", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("spread_by_id", sa.Uuid(), nullable=False),
        sa.Column("undone_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("undone_by_id", sa.Uuid(), nullable=True),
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
        sa.CheckConstraint("basis IN ('value', 'quantity')", name=op.f("ck_landed_costs_basis")),
        sa.CheckConstraint(
            "(undone_at IS NULL) = (undone_by_id IS NULL)",
            name=op.f("ck_landed_costs_undone_by_somebody"),
        ),
        sa.CheckConstraint("amount > 0", name=op.f("ck_landed_costs_amount_positive")),
        sa.CheckConstraint("exchange_rate > 0", name=op.f("ck_landed_costs_rate_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_landed_costs_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_invoice_id"],
            ["supplier_invoices.organization_id", "supplier_invoices.id"],
            name=op.f("fk_landed_costs_organization_id_supplier_invoice_id_supplier_invoices"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_landed_costs_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["spread_by_id"], ["users.id"], name=op.f("fk_landed_costs_spread_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["undone_by_id"], ["users.id"], name=op.f("fk_landed_costs_undone_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_landed_costs_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_landed_costs")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_landed_costs_organization_id_id")
        ),
    )
    op.create_index(
        "uq_landed_costs_spread_once",
        "landed_costs",
        ["organization_id", "supplier_invoice_id"],
        unique=True,
        postgresql_where=sa.text("undone_at IS NULL"),
    )
    op.create_table(
        "supplier_invoice_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_invoice_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("purchase_order_line_id", sa.Uuid(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("charge_kind", sa.String(length=20), nullable=True),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=False),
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
            "charge_kind IN ('delivery', 'customs', 'insurance', 'handling', 'other')",
            name=op.f("ck_supplier_invoice_lines_charge_kind"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(purchase_order_line_id, charge_kind) = 1 AND (purchase_order_line_id IS NULL) = (quantity IS NULL) AND (purchase_order_line_id IS NULL) = (unit_price IS NULL)",
            name=op.f("ck_supplier_invoice_lines_goods_or_a_charge"),
        ),
        sa.CheckConstraint(
            "quantity > 0", name=op.f("ck_supplier_invoice_lines_quantity_positive")
        ),
        sa.CheckConstraint(
            "unit_price >= 0 AND amount >= 0", name=op.f("ck_supplier_invoice_lines_never_negative")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "purchase_order_line_id"],
            ["purchase_order_lines.organization_id", "purchase_order_lines.id"],
            name="fk_supplier_invoice_lines_order_line",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_invoice_id"],
            ["supplier_invoices.organization_id", "supplier_invoices.id"],
            name=op.f(
                "fk_supplier_invoice_lines_organization_id_supplier_invoice_id_supplier_invoices"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_invoice_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_invoice_lines")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_invoice_lines_organization_id_id")
        ),
        sa.UniqueConstraint(
            "supplier_invoice_id",
            "position",
            name=op.f("uq_supplier_invoice_lines_supplier_invoice_id_position"),
        ),
    )
    op.create_index(
        "ix_supplier_invoice_lines_order_line",
        "supplier_invoice_lines",
        ["organization_id", "purchase_order_line_id"],
        unique=False,
    )
    op.create_table(
        "landed_cost_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("landed_cost_id", sa.Uuid(), nullable=False),
        sa.Column("goods_receipt_line_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("stock_value", sa.Numeric(precision=19, scale=4), nullable=False),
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
            "stock_value BETWEEN 0 AND amount", name=op.f("ck_landed_cost_lines_stock_has_a_part")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "goods_receipt_line_id"],
            ["goods_receipt_lines.organization_id", "goods_receipt_lines.id"],
            name=op.f(
                "fk_landed_cost_lines_organization_id_goods_receipt_line_id_goods_receipt_lines"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "landed_cost_id"],
            ["landed_costs.organization_id", "landed_costs.id"],
            name=op.f("fk_landed_cost_lines_organization_id_landed_cost_id_landed_costs"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_landed_cost_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_landed_cost_lines")),
        sa.UniqueConstraint(
            "landed_cost_id",
            "goods_receipt_line_id",
            name=op.f("uq_landed_cost_lines_landed_cost_id_goods_receipt_line_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_landed_cost_lines_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_landed_cost_lines_organization_id_goods_receipt_line_id"),
        "landed_cost_lines",
        ["organization_id", "goods_receipt_line_id"],
        unique=False,
    )
    # ### end Alembic commands ###
    _swap_checks(billed=True)
    _protect_ledger()
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    # Without `billed`, such an order was received in full.
    op.execute("UPDATE purchase_orders SET status = 'received' WHERE status = 'billed'")
    _swap_checks(billed=False)
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(
        op.f("ix_landed_cost_lines_organization_id_goods_receipt_line_id"),
        table_name="landed_cost_lines",
    )
    op.drop_table("landed_cost_lines")
    op.drop_index("ix_supplier_invoice_lines_order_line", table_name="supplier_invoice_lines")
    op.drop_table("supplier_invoice_lines")
    op.drop_index(
        "uq_landed_costs_spread_once",
        table_name="landed_costs",
        postgresql_where=sa.text("undone_at IS NULL"),
    )
    op.drop_table("landed_costs")
    op.drop_index(
        "uq_supplier_invoices_supplier_number",
        table_name="supplier_invoices",
        postgresql_where=sa.text("status <> 'cancelled'"),
    )
    op.drop_index(
        op.f("ix_supplier_invoices_search_text"),
        table_name="supplier_invoices",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(
        op.f("ix_supplier_invoices_organization_id_status"), table_name="supplier_invoices"
    )
    op.drop_index(
        op.f("ix_supplier_invoices_organization_id_purchase_order_id"),
        table_name="supplier_invoices",
    )
    op.drop_index(
        op.f("ix_supplier_invoices_organization_id_invoice_date"), table_name="supplier_invoices"
    )
    op.drop_table("supplier_invoices")
    op.drop_index(
        op.f("ix_stock_revaluations_organization_id_source_id"), table_name="stock_revaluations"
    )
    op.drop_index(
        op.f("ix_stock_revaluations_organization_id_product_id"), table_name="stock_revaluations"
    )
    op.drop_table("stock_revaluations")
    op.drop_table("procurement_settings")
    # ### end Alembic commands ###
