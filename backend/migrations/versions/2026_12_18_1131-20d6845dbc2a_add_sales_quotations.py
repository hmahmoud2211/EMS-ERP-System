"""add sales quotations

Revision ID: 20d6845dbc2a
Revises: 9d5e36b7fce5
Create Date: 2026-12-18 11:31:07.517728+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20d6845dbc2a"
down_revision: str | Sequence[str] | None = "9d5e36b7fce5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "sales.view": ("View quotations", "عرض عروض الأسعار"),
    "sales.create": ("Prepare quotations", "إعداد عروض الأسعار"),
    "sales.update": (
        "Change quotations, send them for approval and to the customer, and write down the"
        " customer's answer",
        "تعديل عروض الأسعار وإرسالها للاعتماد وللعميل وتسجيل رد العميل",
    ),
    "sales.delete": (
        "Delete quotations never sent for approval",
        "حذف عروض الأسعار التي لم تُرسل للاعتماد",
    ),
    "sales.quotations.cost_view": (
        "See what quotations cost and their margins",
        "الاطلاع على تكاليف عروض الأسعار وهوامش ربحها",
    ),
}
_SENSITIVE = frozenset({"sales.quotations.cost_view"})
_VIEW = ("sales.view",)
_VIEW_COSTS = ("sales.view", "sales.quotations.cost_view")
# As in the role matrix (PERMISSIONS §6.3). Approving is the workflow's, not a permission (D-126).
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", _VIEW_COSTS),
    ("auditor", "all", _VIEW_COSTS),
    ("general_manager", "organization", _VIEW_COSTS),
    ("finance_manager", "organization", _VIEW_COSTS),
    ("accountant", "organization", _VIEW),
    ("project_manager", "organization", _VIEW),
    ("department_manager", "department", _VIEW),
    ("sales_manager", "organization", tuple(_PERMISSIONS)),
    (
        "sales_engineer",
        "own",
        ("sales.view", "sales.create", "sales.update", "sales.quotations.cost_view"),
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


def upgrade() -> None:
    op.create_table(
        "quotations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("opportunity_id", sa.Uuid(), nullable=True),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("revision_no", sa.SmallInteger(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(title, ''))",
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
            "status IN ('draft', 'in_review', 'returned', 'approved', 'rejected', 'sent', 'accepted', 'declined', 'expired', 'superseded')",
            name=op.f("ck_quotations_status"),
        ),
        sa.CheckConstraint("revision_no >= 1", name=op.f("ck_quotations_revision_no_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_quotations_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.customer_id", "opportunities.id"],
            name=op.f("fk_quotations_organization_id_customer_id_opportunity_id_opportunities"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_quotations_organization_id_customer_id_customers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_quotations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_quotations_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_quotations_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quotations")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_quotations_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_quotations_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_quotations_organization_id_customer_id"),
        "quotations",
        ["organization_id", "customer_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quotations_organization_id_customer_id_opportunity_id"),
        "quotations",
        ["organization_id", "customer_id", "opportunity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quotations_organization_id_owner_user_id_status"),
        "quotations",
        ["organization_id", "owner_user_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quotations_search_text"),
        "quotations",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "quotation_revisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("quotation_id", sa.Uuid(), nullable=False),
        sa.Column("revision_no", sa.SmallInteger(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("contact_id", sa.Uuid(), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("discount_percent", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("discount_amount", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("tax_percent", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("payment_terms", sa.Text(), nullable=True),
        sa.Column("delivery_terms", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "subtotal", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False
        ),
        sa.Column(
            "discount_total", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False
        ),
        sa.Column(
            "tax_total", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False
        ),
        sa.Column("total", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False),
        sa.Column(
            "cost_total", sa.Numeric(precision=19, scale=4), server_default="0", nullable=False
        ),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_on", sa.Date(), nullable=True),
        sa.Column("answered_on", sa.Date(), nullable=True),
        sa.Column("answer_note", sa.String(length=1000), nullable=True),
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
            "(status IN ('accepted', 'declined')) = (answered_on IS NOT NULL)",
            name=op.f("ck_quotation_revisions_answered_has_day"),
        ),
        sa.CheckConstraint(
            "sent_on IS NULL OR status IN ('sent', 'accepted', 'declined', 'expired', 'superseded')",
            name=op.f("ck_quotation_revisions_unsent_has_no_day"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'returned', 'approved', 'rejected', 'sent', 'accepted', 'declined', 'expired', 'superseded')",
            name=op.f("ck_quotation_revisions_status"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('sent', 'accepted', 'declined', 'expired') OR sent_on IS NOT NULL",
            name=op.f("ck_quotation_revisions_sent_has_day"),
        ),
        sa.CheckConstraint(
            "answered_on >= sent_on", name=op.f("ck_quotation_revisions_answered_after_sent")
        ),
        sa.CheckConstraint(
            "char_length(delivery_terms) <= 2000",
            name=op.f("ck_quotation_revisions_delivery_terms_length"),
        ),
        sa.CheckConstraint(
            "char_length(notes) <= 4000", name=op.f("ck_quotation_revisions_notes_length")
        ),
        sa.CheckConstraint(
            "char_length(payment_terms) <= 2000",
            name=op.f("ck_quotation_revisions_payment_terms_length"),
        ),
        sa.CheckConstraint(
            "discount_amount >= 0", name=op.f("ck_quotation_revisions_discount_amount_not_negative")
        ),
        sa.CheckConstraint(
            "discount_percent BETWEEN 0 AND 100",
            name=op.f("ck_quotation_revisions_discount_percent_range"),
        ),
        sa.CheckConstraint(
            "discount_percent IS NULL OR discount_amount IS NULL",
            name=op.f("ck_quotation_revisions_one_discount"),
        ),
        sa.CheckConstraint(
            "revision_no >= 1", name=op.f("ck_quotation_revisions_revision_no_positive")
        ),
        sa.CheckConstraint(
            "subtotal >= 0 AND discount_total <= subtotal AND discount_total >= 0 AND tax_total >= 0 AND total >= 0 AND cost_total >= 0",
            name=op.f("ck_quotation_revisions_totals_not_negative"),
        ),
        sa.CheckConstraint(
            "tax_percent BETWEEN 0 AND 100", name=op.f("ck_quotation_revisions_tax_percent_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_quotation_revisions_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_quotation_revisions_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "contact_id"],
            ["customer_contacts.organization_id", "customer_contacts.id"],
            name=op.f("fk_quotation_revisions_organization_id_contact_id_customer_contacts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "quotation_id"],
            ["quotations.organization_id", "quotations.id"],
            name=op.f("fk_quotation_revisions_organization_id_quotation_id_quotations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_quotation_revisions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_quotation_revisions_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quotation_revisions")),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            "quotation_id",
            name=op.f("uq_quotation_revisions_organization_id_id_quotation_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_quotation_revisions_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "quotation_id",
            "revision_no",
            name=op.f("uq_quotation_revisions_organization_id_quotation_id_revision_no"),
        ),
    )
    op.create_index(
        op.f("ix_quotation_revisions_currency_code"),
        "quotation_revisions",
        ["currency_code"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quotation_revisions_organization_id_contact_id"),
        "quotation_revisions",
        ["organization_id", "contact_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_quotation_revisions_status_valid_until"),
        "quotation_revisions",
        ["status", "valid_until"],
        unique=False,
    )
    op.create_index(
        "uq_quotation_revisions_working",
        "quotation_revisions",
        ["organization_id", "quotation_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('draft', 'in_review', 'returned')"),
    )
    op.create_table(
        "quotation_sections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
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
        sa.CheckConstraint("position >= 1", name=op.f("ck_quotation_sections_position_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_quotation_sections_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "revision_id"],
            ["quotation_revisions.organization_id", "quotation_revisions.id"],
            name=op.f("fk_quotation_sections_organization_id_revision_id_quotation_revisions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_quotation_sections_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_quotation_sections_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quotation_sections")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_quotation_sections_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "revision_id",
            "id",
            name=op.f("uq_quotation_sections_organization_id_revision_id_id"),
        ),
    )
    op.create_index(
        op.f("ix_quotation_sections_organization_id_revision_id_position"),
        "quotation_sections",
        ["organization_id", "revision_id", "position"],
        unique=False,
    )
    op.create_table(
        "quotation_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("revision_id", sa.Uuid(), nullable=False),
        sa.Column("section_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("quantity", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("cost_amount", sa.Numeric(precision=19, scale=4), nullable=True),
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
            "kind IN ('equipment', 'labor', 'installation', 'engineering', 'subcontractor', 'shipping_customs', 'other')",
            name=op.f("ck_quotation_lines_kind"),
        ),
        sa.CheckConstraint(
            "(unit_cost IS NULL) = (cost_amount IS NULL)",
            name=op.f("ck_quotation_lines_cost_has_amount"),
        ),
        sa.CheckConstraint(
            "char_length(btrim(description)) > 0",
            name=op.f("ck_quotation_lines_description_present"),
        ),
        sa.CheckConstraint(
            "char_length(btrim(unit)) > 0", name=op.f("ck_quotation_lines_unit_present")
        ),
        sa.CheckConstraint("position >= 1", name=op.f("ck_quotation_lines_position_positive")),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_quotation_lines_quantity_positive")),
        sa.CheckConstraint(
            "unit_cost >= 0 AND cost_amount >= 0", name=op.f("ck_quotation_lines_cost_not_negative")
        ),
        sa.CheckConstraint(
            "unit_price >= 0 AND amount >= 0", name=op.f("ck_quotation_lines_price_not_negative")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_quotation_lines_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "revision_id", "section_id"],
            [
                "quotation_sections.organization_id",
                "quotation_sections.revision_id",
                "quotation_sections.id",
            ],
            name=op.f(
                "fk_quotation_lines_organization_id_revision_id_section_id_quotation_sections"
            ),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_quotation_lines_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_quotation_lines_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quotation_lines")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_quotation_lines_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_quotation_lines_organization_id_revision_id_section_id_position"),
        "quotation_lines",
        ["organization_id", "revision_id", "section_id", "position"],
        unique=False,
    )
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_index(
        op.f("ix_quotation_lines_organization_id_revision_id_section_id_position"),
        table_name="quotation_lines",
    )
    op.drop_table("quotation_lines")
    op.drop_index(
        op.f("ix_quotation_sections_organization_id_revision_id_position"),
        table_name="quotation_sections",
    )
    op.drop_table("quotation_sections")
    op.drop_index(
        "uq_quotation_revisions_working",
        table_name="quotation_revisions",
        postgresql_where=sa.text("status IN ('draft', 'in_review', 'returned')"),
    )
    op.drop_index(
        op.f("ix_quotation_revisions_status_valid_until"), table_name="quotation_revisions"
    )
    op.drop_index(
        op.f("ix_quotation_revisions_organization_id_contact_id"), table_name="quotation_revisions"
    )
    op.drop_index(op.f("ix_quotation_revisions_currency_code"), table_name="quotation_revisions")
    op.drop_table("quotation_revisions")
    op.drop_index(
        op.f("ix_quotations_search_text"),
        table_name="quotations",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(
        op.f("ix_quotations_organization_id_owner_user_id_status"), table_name="quotations"
    )
    op.drop_index(
        op.f("ix_quotations_organization_id_customer_id_opportunity_id"), table_name="quotations"
    )
    op.drop_index(op.f("ix_quotations_organization_id_customer_id"), table_name="quotations")
    op.drop_table("quotations")
