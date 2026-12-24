"""add suppliers

Revision ID: 3053f03e132d
Revises: 5b4c716f8e43
Create Date: 2026-12-24 13:19:41.257007+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "3053f03e132d"
down_revision: str | Sequence[str] | None = "5b4c716f8e43"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "procurement.view": ("View suppliers and what is purchased", "عرض الموردين والمشتريات"),
    "procurement.suppliers.manage": (
        "Set up suppliers, their contacts, prices, and evaluations",
        "إعداد الموردين وجهات اتصالهم وأسعارهم وتقييماتهم",
    ),
    "procurement.suppliers.approve": (
        "Decide which suppliers are on the approved list",
        "تحديد الموردين المدرجين في قائمة المعتمدين",
    ),
    "procurement.prices.view": ("View suppliers' prices", "عرض أسعار الموردين"),
    "procurement.bank_details.manage": (
        "Ask for suppliers' bank accounts, and approve those that others asked for",
        "طلب إضافة الحسابات البنكية للموردين، واعتماد ما طلبه آخرون",
    ),
}
_SENSITIVE = frozenset({"procurement.prices.view", "procurement.bank_details.manage"})
_ALL = tuple(_PERMISSIONS)
_VIEW, _MANAGE, _APPROVE, _PRICES, _BANK_DETAILS = _ALL
# As in the role matrix (PERMISSIONS §6.4, D-166). The project roles get theirs with the `project`
# scope (P6-15). Two roles hold the bank details, so one can confirm what the other asks for.
_GRANTS = (
    ("super_admin", "all", _ALL),
    ("ceo", "all", (_VIEW, _APPROVE, _PRICES)),
    ("auditor", "all", (_VIEW, _PRICES)),
    ("general_manager", "organization", (_VIEW, _APPROVE, _PRICES)),
    ("department_manager", "department", (_VIEW,)),
    ("finance_manager", "organization", (_VIEW, _PRICES, _BANK_DETAILS)),
    ("accountant", "organization", (_VIEW,)),
    ("procurement_manager", "organization", _ALL),
    ("purchasing_officer", "organization", (_VIEW, _MANAGE, _PRICES)),
    ("warehouse_manager", "branch", (_VIEW,)),
    ("warehouse_keeper", "branch", (_VIEW,)),
    ("maintenance_engineer", "own", (_VIEW,)),
    ("it_admin", "organization", (_VIEW,)),
)
# What was approved is what is paid to: an account's details never change, nor who asked for it, and
# a decision isn't taken back (SoD-09).
_KEEP_BANK_DETAILS = """
CREATE FUNCTION keep_supplier_bank_details() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (OLD.organization_id, OLD.supplier_id, OLD.bank_name, OLD.holder_name, OLD.number_type,
        OLD.number_sealed, OLD.number_ending, OLD.swift_code, OLD.currency_code, OLD.replaces_id,
        OLD.requested_by_id)
        IS DISTINCT FROM
       (NEW.organization_id, NEW.supplier_id, NEW.bank_name, NEW.holder_name, NEW.number_type,
        NEW.number_sealed, NEW.number_ending, NEW.swift_code, NEW.currency_code, NEW.replaces_id,
        NEW.requested_by_id)
    THEN
        RAISE EXCEPTION 'The details of a supplier''s bank account never change'
            USING ERRCODE = 'restrict_violation';
    END IF;
    IF OLD.status <> 'pending' AND (
        (OLD.decided_by_id, OLD.decided_at, OLD.decision_note)
            IS DISTINCT FROM (NEW.decided_by_id, NEW.decided_at, NEW.decision_note)
        OR (OLD.status <> NEW.status AND NOT (OLD.status = 'approved' AND NEW.status = 'closed'))
    ) THEN
        RAISE EXCEPTION 'A decision on a supplier''s bank account is final'
            USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
END
$$
"""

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
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table(
        "supplier_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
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
            "status IN ('active', 'inactive')", name=op.f("ck_supplier_categories_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_supplier_categories_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_supplier_categories_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_categories_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_supplier_categories_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_categories")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_supplier_categories_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_categories_organization_id_id")
        ),
    )
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("tax_registration_no", sa.String(length=50), nullable=True),
        sa.Column("commercial_registration_no", sa.String(length=50), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("website", sa.String(length=200), nullable=True),
        sa.Column("country_code", sa.CHAR(length=2), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("address", sa.String(length=300), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("payment_terms_days", sa.SmallInteger(), nullable=True),
        sa.Column("payment_terms_note", sa.String(length=300), nullable=True),
        sa.Column("lead_time_days", sa.SmallInteger(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "approval_status", sa.String(length=20), server_default="unreviewed", nullable=False
        ),
        sa.Column("approval_decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approval_decided_by_id", sa.Uuid(), nullable=True),
        sa.Column("approval_note", sa.String(length=500), nullable=True),
        sa.Column("finance_partner_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(name_en, '') || ' ' || coalesce(name_ar, '') || ' ' || coalesce(tax_registration_no, ''))",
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
            "(approval_status = 'unreviewed') = (approval_decided_at IS NULL) AND (approval_decided_at IS NULL) = (approval_decided_by_id IS NULL)",
            name=op.f("ck_suppliers_approval_decided_by_somebody"),
        ),
        sa.CheckConstraint(
            "approval_status <> 'refused' OR approval_note IS NOT NULL",
            name=op.f("ck_suppliers_refusal_has_a_reason"),
        ),
        sa.CheckConstraint(
            "approval_status IN ('unreviewed', 'approved', 'refused')",
            name=op.f("ck_suppliers_approval_status"),
        ),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_suppliers_status")),
        sa.CheckConstraint("char_length(notes) <= 4000", name=op.f("ck_suppliers_notes_length")),
        sa.CheckConstraint(
            "lead_time_days BETWEEN 0 AND 730", name=op.f("ck_suppliers_lead_time_days_range")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_suppliers_name_present")
        ),
        sa.CheckConstraint(
            "payment_terms_days BETWEEN 0 AND 730",
            name=op.f("ck_suppliers_payment_terms_days_range"),
        ),
        sa.ForeignKeyConstraint(
            ["approval_decided_by_id"],
            ["users.id"],
            name=op.f("fk_suppliers_approval_decided_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["country_code"], ["countries.code"], name=op.f("fk_suppliers_country_code_countries")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_suppliers_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_suppliers_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "finance_partner_id"],
            ["finance_partners.organization_id", "finance_partners.id"],
            name=op.f("fk_suppliers_organization_id_finance_partner_id_finance_partners"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_suppliers_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_suppliers_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_suppliers")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_suppliers_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_suppliers_organization_id_number")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "tax_registration_no",
            name=op.f("uq_suppliers_organization_id_tax_registration_no"),
        ),
    )
    op.create_index(
        op.f("ix_suppliers_search_text"),
        "suppliers",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "supplier_bank_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("replaces_id", sa.Uuid(), nullable=True),
        sa.Column("bank_name", sa.String(length=200), nullable=False),
        sa.Column("holder_name", sa.String(length=200), nullable=False),
        sa.Column("number_type", sa.String(length=10), nullable=False),
        sa.Column("number_sealed", sa.LargeBinary(), nullable=False),
        sa.Column("number_ending", sa.String(length=4), nullable=True),
        sa.Column("swift_code", sa.String(length=11), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_note", sa.String(length=500), nullable=True),
        sa.Column("requested_by_id", sa.Uuid(), nullable=False),
        sa.Column("decided_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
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
            "(decided_by_id IS NOT NULL) = (status IN ('approved', 'rejected', 'closed')) AND (decided_by_id IS NULL) = (decided_at IS NULL)",
            name=op.f("ck_supplier_bank_accounts_decided_by_somebody"),
        ),
        sa.CheckConstraint(
            "number_type IN ('iban', 'local')", name=op.f("ck_supplier_bank_accounts_number_type")
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled', 'closed')",
            name=op.f("ck_supplier_bank_accounts_status"),
        ),
        sa.CheckConstraint(
            "decided_by_id <> requested_by_id",
            name=op.f("ck_supplier_bank_accounts_decided_by_another"),
        ),
        sa.CheckConstraint(
            "replaces_id <> id", name=op.f("ck_supplier_bank_accounts_replaces_another")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_supplier_bank_accounts_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_supplier_bank_accounts_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["decided_by_id"],
            ["users.id"],
            name=op.f("fk_supplier_bank_accounts_decided_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "replaces_id"],
            ["supplier_bank_accounts.organization_id", "supplier_bank_accounts.id"],
            name="fk_supplier_bank_accounts_replaces",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name=op.f("fk_supplier_bank_accounts_organization_id_supplier_id_suppliers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_bank_accounts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_id"],
            ["users.id"],
            name=op.f("fk_supplier_bank_accounts_requested_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_supplier_bank_accounts_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_bank_accounts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_bank_accounts_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_supplier_bank_accounts_organization_id_supplier_id"),
        "supplier_bank_accounts",
        ["organization_id", "supplier_id"],
        unique=False,
    )
    op.create_index(
        "uq_supplier_bank_accounts_replaces",
        "supplier_bank_accounts",
        ["replaces_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending', 'approved', 'closed')"),
    )
    op.create_table(
        "supplier_category_links",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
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
            ["organization_id", "category_id"],
            ["supplier_categories.organization_id", "supplier_categories.id"],
            name="fk_supplier_category_links_category",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name="fk_supplier_category_links_supplier",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_category_links_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_category_links")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_category_links_organization_id_id")
        ),
        sa.UniqueConstraint(
            "supplier_id",
            "category_id",
            name=op.f("uq_supplier_category_links_supplier_id_category_id"),
        ),
    )
    op.create_index(
        op.f("ix_supplier_category_links_organization_id_category_id"),
        "supplier_category_links",
        ["organization_id", "category_id"],
        unique=False,
    )
    op.create_table(
        "supplier_contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("job_title", sa.String(length=100), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("mobile", sa.String(length=30), nullable=True),
        sa.Column("is_primary", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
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
            "active OR NOT is_primary", name=op.f("ck_supplier_contacts_primary_is_active")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_supplier_contacts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name=op.f("fk_supplier_contacts_organization_id_supplier_id_suppliers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_contacts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_supplier_contacts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_contacts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_contacts_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "supplier_id",
            "id",
            name=op.f("uq_supplier_contacts_organization_id_supplier_id_id"),
        ),
    )
    op.create_index(
        "uq_supplier_contacts_primary",
        "supplier_contacts",
        ["supplier_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
    )
    op.create_table(
        "supplier_evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("evaluated_on", sa.Date(), nullable=False),
        sa.Column("quality", sa.SmallInteger(), nullable=False),
        sa.Column("delivery", sa.SmallInteger(), nullable=False),
        sa.Column("price", sa.SmallInteger(), nullable=False),
        sa.Column("service", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.String(length=1000), nullable=True),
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
            "delivery BETWEEN 1 AND 5", name=op.f("ck_supplier_evaluations_delivery_range")
        ),
        sa.CheckConstraint(
            "price BETWEEN 1 AND 5", name=op.f("ck_supplier_evaluations_price_range")
        ),
        sa.CheckConstraint(
            "quality BETWEEN 1 AND 5", name=op.f("ck_supplier_evaluations_quality_range")
        ),
        sa.CheckConstraint(
            "service BETWEEN 1 AND 5", name=op.f("ck_supplier_evaluations_service_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_supplier_evaluations_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name=op.f("fk_supplier_evaluations_organization_id_supplier_id_suppliers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_evaluations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_supplier_evaluations_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_evaluations")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_evaluations_organization_id_id")
        ),
    )
    op.create_index(
        "ix_supplier_evaluations_supplier",
        "supplier_evaluations",
        ["organization_id", "supplier_id", "evaluated_on"],
        unique=False,
    )
    op.create_table(
        "supplier_prices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_part_number", sa.String(length=100), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column(
            "min_quantity", sa.Numeric(precision=18, scale=4), server_default="0", nullable=False
        ),
        sa.Column("lead_time_days", sa.SmallInteger(), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=True),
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
        postgresql.ExcludeConstraint(
            (sa.literal_column("supplier_id"), "="),
            (sa.literal_column("product_id"), "="),
            (sa.literal_column("currency_code"), "="),
            (sa.literal_column("min_quantity"), "="),
            (sa.text("daterange(valid_from, valid_until, '[]')"), "&&"),
            using="gist",
            name="ex_supplier_prices_no_overlap",
        ),
        sa.CheckConstraint(
            "lead_time_days BETWEEN 0 AND 730", name=op.f("ck_supplier_prices_lead_time_days_range")
        ),
        sa.CheckConstraint(
            "min_quantity >= 0", name=op.f("ck_supplier_prices_quantity_never_negative")
        ),
        sa.CheckConstraint("unit_price >= 0", name=op.f("ck_supplier_prices_price_never_negative")),
        sa.CheckConstraint(
            "valid_until >= valid_from", name=op.f("ck_supplier_prices_valid_days_in_order")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_supplier_prices_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_supplier_prices_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_supplier_prices_organization_id_product_id_products"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name=op.f("fk_supplier_prices_organization_id_supplier_id_suppliers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_supplier_prices_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_supplier_prices_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_supplier_prices")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_supplier_prices_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_supplier_prices_organization_id_product_id"),
        "supplier_prices",
        ["organization_id", "product_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_supplier_prices_organization_id_supplier_id"),
        "supplier_prices",
        ["organization_id", "supplier_id"],
        unique=False,
    )
    # ### end Alembic commands ###
    op.execute(_KEEP_BANK_DETAILS)
    op.execute(
        "CREATE TRIGGER supplier_bank_accounts_keep_details BEFORE UPDATE ON supplier_bank_accounts"
        " FOR EACH ROW EXECUTE FUNCTION keep_supplier_bank_details()"
    )
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(
        op.f("ix_supplier_prices_organization_id_supplier_id"), table_name="supplier_prices"
    )
    op.drop_index(
        op.f("ix_supplier_prices_organization_id_product_id"), table_name="supplier_prices"
    )
    op.drop_table("supplier_prices")
    op.drop_index("ix_supplier_evaluations_supplier", table_name="supplier_evaluations")
    op.drop_table("supplier_evaluations")
    op.drop_index(
        "uq_supplier_contacts_primary",
        table_name="supplier_contacts",
        postgresql_where=sa.text("is_primary"),
    )
    op.drop_table("supplier_contacts")
    op.drop_index(
        op.f("ix_supplier_category_links_organization_id_category_id"),
        table_name="supplier_category_links",
    )
    op.drop_table("supplier_category_links")
    op.drop_index(
        "uq_supplier_bank_accounts_replaces",
        table_name="supplier_bank_accounts",
        postgresql_where=sa.text("status IN ('pending', 'approved', 'closed')"),
    )
    op.drop_index(
        op.f("ix_supplier_bank_accounts_organization_id_supplier_id"),
        table_name="supplier_bank_accounts",
    )
    op.drop_table("supplier_bank_accounts")
    op.drop_index(
        op.f("ix_suppliers_search_text"),
        table_name="suppliers",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_table("suppliers")
    op.drop_table("supplier_categories")
    # ### end Alembic commands ###
    op.execute("DROP FUNCTION keep_supplier_bank_details()")
