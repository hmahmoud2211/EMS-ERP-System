"""add crm

Revision ID: 603406dffff1
Revises: fb7f090700d3
Create Date: 2026-12-17 19:47:36.313752+00:00
"""

import uuid
from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op


revision: str = "603406dffff1"
down_revision: str | Sequence[str] | None = "fb7f090700d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "crm.view": (
        "View customers and what is in the pipeline",
        "عرض العملاء وما في مسار المبيعات",
    ),
    "crm.create": (
        "Add customers, leads, and opportunities",
        "إضافة العملاء والعملاء المحتملين والفرص",
    ),
    "crm.update": (
        "Change customers, leads, and opportunities",
        "تعديل العملاء والعملاء المحتملين والفرص",
    ),
    "crm.delete": (
        "Delete customers, leads, and opportunities",
        "حذف العملاء والعملاء المحتملين والفرص",
    ),
    "crm.pipeline.manage": (
        "Set up stages, segments, lead sources, and reasons for losing",
        "إعداد المراحل وشرائح العملاء ومصادر العملاء المحتملين وأسباب الخسارة",
    ),
    "crm.activities.manage": (
        "Plan calls, meetings, and follow-ups, and write down what came of them",
        "التخطيط للمكالمات والاجتماعات والمتابعات وتسجيل نتائجها",
    ),
}
_VIEW = ("crm.view",)
# As in the role matrix (PERMISSIONS §6.3).
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", _VIEW),
    ("auditor", "all", _VIEW),
    ("general_manager", "organization", _VIEW),
    ("finance_manager", "organization", _VIEW),
    ("accountant", "organization", _VIEW),
    ("project_manager", "organization", _VIEW),
    ("department_manager", "department", _VIEW),
    ("maintenance_engineer", "own", _VIEW),
    ("sales_manager", "organization", tuple(_PERMISSIONS)),
    (
        "sales_engineer",
        "own",
        ("crm.view", "crm.create", "crm.update", "crm.activities.manage"),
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


# What an organization starts with (requirements §11). It can change all of it.
_STAGES = (
    ("New lead", "عميل محتمل جديد", "open", 10),
    ("Contacted", "تم التواصل", "open", 20),
    ("Qualified", "مؤهل", "open", 40),
    ("Technical evaluation", "التقييم الفني", "open", 50),
    ("Quotation", "عرض السعر", "open", 60),
    ("Negotiation", "التفاوض", "open", 80),
    ("Won", "فوز", "won", 100),
    ("Lost", "خسارة", "lost", 0),
)
_SOURCES = (
    ("Referral", "توصية"),
    ("Existing customer", "عميل حالي"),
    ("Website", "الموقع الإلكتروني"),
    ("Phone call", "مكالمة هاتفية"),
    ("Exhibition", "معرض"),
    ("Tender announcement", "إعلان مناقصة"),
)
_LOST_REASONS = (
    ("Price", "السعر"),
    ("Another supplier was chosen", "اختيار مورد آخر"),
    ("Technical requirements not met", "عدم استيفاء المتطلبات الفنية"),
    ("Delivery time", "مدة التوريد"),
    ("The project was cancelled", "إلغاء المشروع"),
    ("No answer", "عدم الرد"),
)


def _list_table(name: str, *columns: sa.ColumnClause[Any]) -> sa.TableClause:
    return sa.table(
        name,
        sa.column("id", sa.Uuid),
        sa.column("organization_id", sa.Uuid),
        sa.column("name_en", sa.String),
        sa.column("name_ar", sa.String),
        *columns,
    )


_stages = _list_table(
    "pipeline_stages",
    sa.column("outcome", sa.String),
    sa.column("position", sa.SmallInteger),
    sa.column("probability", sa.Numeric),
)


def _set_up_pipelines() -> None:
    """Of the organizations there are. A new one gets its own when it is created."""
    for organization_id in op.get_bind().execute(sa.text("SELECT id FROM organizations")).scalars():
        stages = [
            {
                "id": uuid.uuid7(),
                "organization_id": organization_id,
                "name_en": english,
                "name_ar": arabic,
                "outcome": outcome,
                "position": position,
                "probability": probability,
            }
            for position, (english, arabic, outcome, probability) in enumerate(_STAGES, start=1)
        ]
        op.bulk_insert(_stages, stages)
        for table, names in (("lead_sources", _SOURCES), ("lost_reasons", _LOST_REASONS)):
            entries = [
                {
                    "id": uuid.uuid7(),
                    "organization_id": organization_id,
                    "name_en": english,
                    "name_ar": arabic,
                }
                for english, arabic in names
            ]
            op.bulk_insert(_list_table(table), entries)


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


def upgrade() -> None:
    op.create_table(
        "customer_segments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("name_ar", sa.String(length=100), nullable=True),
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
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_customer_segments_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_customer_segments_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_customer_segments_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_customer_segments_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customer_segments")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_customer_segments_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_ar", name=op.f("uq_customer_segments_organization_id_name_ar")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_en", name=op.f("uq_customer_segments_organization_id_name_en")
        ),
    )
    op.create_table(
        "lead_sources",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("name_ar", sa.String(length=100), nullable=True),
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
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_lead_sources_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_lead_sources_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_lead_sources_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_lead_sources_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lead_sources")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_lead_sources_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_ar", name=op.f("uq_lead_sources_organization_id_name_ar")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_en", name=op.f("uq_lead_sources_organization_id_name_en")
        ),
    )
    op.create_table(
        "lost_reasons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("name_ar", sa.String(length=100), nullable=True),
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
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_lost_reasons_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_lost_reasons_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_lost_reasons_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_lost_reasons_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lost_reasons")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_lost_reasons_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_ar", name=op.f("uq_lost_reasons_organization_id_name_ar")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_en", name=op.f("uq_lost_reasons_organization_id_name_en")
        ),
    )
    op.create_table(
        "pipeline_stages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name_en", sa.String(length=100), nullable=True),
        sa.Column("name_ar", sa.String(length=100), nullable=True),
        sa.Column("outcome", sa.String(length=10), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("probability", sa.Numeric(precision=5, scale=2), nullable=False),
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
            "CASE outcome WHEN 'won' THEN probability = 100 WHEN 'lost' THEN probability = 0 ELSE probability BETWEEN 0 AND 100 END",
            name=op.f("ck_pipeline_stages_probability_of_outcome"),
        ),
        sa.CheckConstraint(
            "outcome IN ('open', 'won', 'lost')", name=op.f("ck_pipeline_stages_outcome")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_pipeline_stages_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_pipeline_stages_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_pipeline_stages_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_pipeline_stages_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pipeline_stages")),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            "outcome",
            name=op.f("uq_pipeline_stages_organization_id_id_outcome"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_pipeline_stages_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_ar", name=op.f("uq_pipeline_stages_organization_id_name_ar")
        ),
        sa.UniqueConstraint(
            "organization_id", "name_en", name=op.f("uq_pipeline_stages_organization_id_name_en")
        ),
    )
    op.create_table(
        "customers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("segment_id", sa.Uuid(), nullable=True),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("tax_registration_no", sa.String(length=50), nullable=True),
        sa.Column("commercial_registration_no", sa.String(length=50), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("website", sa.String(length=200), nullable=True),
        sa.Column("country_code", sa.CHAR(length=2), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("address", sa.String(length=300), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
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
        sa.CheckConstraint("kind IN ('company', 'individual')", name=op.f("ck_customers_kind")),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_customers_status")),
        sa.CheckConstraint("char_length(notes) <= 4000", name=op.f("ck_customers_notes_length")),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_customers_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["country_code"], ["countries.code"], name=op.f("fk_customers_country_code_countries")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_customers_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_customers_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "finance_partner_id"],
            ["finance_partners.organization_id", "finance_partners.id"],
            name=op.f("fk_customers_organization_id_finance_partner_id_finance_partners"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "segment_id"],
            ["customer_segments.organization_id", "customer_segments.id"],
            name=op.f("fk_customers_organization_id_segment_id_customer_segments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_customers_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_customers_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_customers_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customers")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_customers_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_customers_organization_id_number")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "tax_registration_no",
            name=op.f("uq_customers_organization_id_tax_registration_no"),
        ),
    )
    op.create_index(
        op.f("ix_customers_organization_id_owner_user_id"),
        "customers",
        ["organization_id", "owner_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_customers_organization_id_segment_id"),
        "customers",
        ["organization_id", "segment_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_customers_search_text"),
        "customers",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "customer_contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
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
            "active OR NOT is_primary", name=op.f("ck_customer_contacts_primary_is_active")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_customer_contacts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_customer_contacts_organization_id_customer_id_customers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_customer_contacts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_customer_contacts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customer_contacts")),
        sa.UniqueConstraint(
            "organization_id",
            "customer_id",
            "id",
            name=op.f("uq_customer_contacts_organization_id_customer_id_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_customer_contacts_organization_id_id")
        ),
    )
    op.create_index(
        "uq_customer_contacts_primary",
        "customer_contacts",
        ["customer_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
    )
    op.create_table(
        "leads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="new", nullable=False),
        sa.Column("company_name", sa.String(length=200), nullable=True),
        sa.Column("contact_name", sa.String(length=200), nullable=True),
        sa.Column("job_title", sa.String(length=100), nullable=True),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("estimated_value", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("customer_id", sa.Uuid(), nullable=True),
        sa.Column("disqualified_reason", sa.String(length=500), nullable=True),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(subject, '') || ' ' || coalesce(company_name, '') || ' ' || coalesce(contact_name, ''))",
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
            "(status = 'disqualified') = (disqualified_reason IS NOT NULL)",
            name=op.f("ck_leads_disqualified_has_reason"),
        ),
        sa.CheckConstraint(
            "status <> 'qualified' OR customer_id IS NOT NULL",
            name=op.f("ck_leads_qualified_has_customer"),
        ),
        sa.CheckConstraint(
            "status IN ('new', 'contacted', 'qualified', 'disqualified')",
            name=op.f("ck_leads_status"),
        ),
        sa.CheckConstraint(
            "(estimated_value IS NULL) = (currency_code IS NULL)",
            name=op.f("ck_leads_value_has_currency"),
        ),
        sa.CheckConstraint("char_length(notes) <= 4000", name=op.f("ck_leads_notes_length")),
        sa.CheckConstraint(
            "company_name IS NOT NULL OR contact_name IS NOT NULL OR customer_id IS NOT NULL",
            name=op.f("ck_leads_somebody"),
        ),
        sa.CheckConstraint("estimated_value >= 0", name=op.f("ck_leads_value_not_negative")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_leads_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"], ["currencies.code"], name=op.f("fk_leads_currency_code_currencies")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_leads_organization_id_customer_id_customers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "source_id"],
            ["lead_sources.organization_id", "lead_sources.id"],
            name=op.f("fk_leads_organization_id_source_id_lead_sources"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leads_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_leads_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_leads_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leads")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_leads_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_leads_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_leads_organization_id_customer_id"),
        "leads",
        ["organization_id", "customer_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leads_organization_id_owner_user_id_status"),
        "leads",
        ["organization_id", "owner_user_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leads_organization_id_source_id"),
        "leads",
        ["organization_id", "source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leads_search_text"),
        "leads",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "customer_ratings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("contact_id", sa.Uuid(), nullable=True),
        sa.Column("rated_on", sa.Date(), nullable=False),
        sa.Column("score", sa.SmallInteger(), nullable=False),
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
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint("score BETWEEN 1 AND 5", name=op.f("ck_customer_ratings_score_range")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_customer_ratings_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "contact_id"],
            ["customer_contacts.organization_id", "customer_contacts.id"],
            name=op.f("fk_customer_ratings_organization_id_contact_id_customer_contacts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_customer_ratings_organization_id_customer_id_customers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_customer_ratings_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_customer_ratings_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customer_ratings")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_customer_ratings_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_customer_ratings_organization_id_contact_id"),
        "customer_ratings",
        ["organization_id", "contact_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_customer_ratings_organization_id_customer_id_rated_on"),
        "customer_ratings",
        ["organization_id", "customer_id", "rated_on"],
        unique=False,
    )
    op.create_table(
        "opportunities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("contact_id", sa.Uuid(), nullable=True),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("stage_id", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.String(length=10), nullable=False),
        sa.Column("probability", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("estimated_value", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("expected_close_on", sa.Date(), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("lost_reason_id", sa.Uuid(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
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
            "(outcome = 'lost') = (lost_reason_id IS NOT NULL)",
            name=op.f("ck_opportunities_lost_has_reason"),
        ),
        sa.CheckConstraint(
            "(outcome = 'open') = (closed_at IS NULL)",
            name=op.f("ck_opportunities_closed_has_time"),
        ),
        sa.CheckConstraint(
            "outcome IN ('open', 'won', 'lost')", name=op.f("ck_opportunities_outcome")
        ),
        sa.CheckConstraint(
            "(estimated_value IS NULL) = (currency_code IS NULL)",
            name=op.f("ck_opportunities_value_has_currency"),
        ),
        sa.CheckConstraint(
            "char_length(description) <= 4000", name=op.f("ck_opportunities_description_length")
        ),
        sa.CheckConstraint(
            "estimated_value >= 0", name=op.f("ck_opportunities_value_not_negative")
        ),
        sa.CheckConstraint(
            "probability BETWEEN 0 AND 100", name=op.f("ck_opportunities_probability_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_opportunities_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_opportunities_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id", "contact_id"],
            [
                "customer_contacts.organization_id",
                "customer_contacts.customer_id",
                "customer_contacts.id",
            ],
            name=op.f("fk_opportunities_organization_id_customer_id_contact_id_customer_contacts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_opportunities_organization_id_customer_id_customers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lead_id"],
            ["leads.organization_id", "leads.id"],
            name=op.f("fk_opportunities_organization_id_lead_id_leads"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lost_reason_id"],
            ["lost_reasons.organization_id", "lost_reasons.id"],
            name=op.f("fk_opportunities_organization_id_lost_reason_id_lost_reasons"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "source_id"],
            ["lead_sources.organization_id", "lead_sources.id"],
            name=op.f("fk_opportunities_organization_id_source_id_lead_sources"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "stage_id", "outcome"],
            ["pipeline_stages.organization_id", "pipeline_stages.id", "pipeline_stages.outcome"],
            name=op.f("fk_opportunities_organization_id_stage_id_outcome_pipeline_stages"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_opportunities_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_opportunities_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_opportunities_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_opportunities")),
        sa.UniqueConstraint(
            "organization_id",
            "customer_id",
            "id",
            name=op.f("uq_opportunities_organization_id_customer_id_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_opportunities_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "lead_id", name=op.f("uq_opportunities_organization_id_lead_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_opportunities_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_opportunities_organization_id_customer_id_contact_id"),
        "opportunities",
        ["organization_id", "customer_id", "contact_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunities_organization_id_lost_reason_id"),
        "opportunities",
        ["organization_id", "lost_reason_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunities_organization_id_owner_user_id_outcome"),
        "opportunities",
        ["organization_id", "owner_user_id", "outcome"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunities_organization_id_source_id"),
        "opportunities",
        ["organization_id", "source_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunities_organization_id_stage_id_expected_close_on"),
        "opportunities",
        ["organization_id", "stage_id", "expected_close_on"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunities_search_text"),
        "opportunities",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "crm_activities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=10), server_default="planned", nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=True),
        sa.Column("contact_id", sa.Uuid(), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=True),
        sa.Column("opportunity_id", sa.Uuid(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("result", sa.Text(), nullable=True),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("remind_minutes_before", sa.SmallInteger(), nullable=True),
        sa.Column("reminded_for", sa.DateTime(timezone=True), nullable=True),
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
            "(status = 'done') = (done_at IS NOT NULL)",
            name=op.f("ck_crm_activities_done_has_time"),
        ),
        sa.CheckConstraint(
            "kind IN ('call', 'meeting', 'visit', 'email', 'follow_up', 'note')",
            name=op.f("ck_crm_activities_kind"),
        ),
        sa.CheckConstraint("status IN ('planned', 'done')", name=op.f("ck_crm_activities_status")),
        sa.CheckConstraint(
            "char_length(notes) <= 4000", name=op.f("ck_crm_activities_notes_length")
        ),
        sa.CheckConstraint(
            "char_length(result) <= 4000", name=op.f("ck_crm_activities_result_length")
        ),
        sa.CheckConstraint(
            "customer_id IS NOT NULL OR (opportunity_id IS NULL AND contact_id IS NULL)",
            name=op.f("ck_crm_activities_of_a_customer"),
        ),
        sa.CheckConstraint(
            "customer_id IS NOT NULL OR lead_id IS NOT NULL",
            name=op.f("ck_crm_activities_with_somebody"),
        ),
        sa.CheckConstraint(
            "remind_minutes_before BETWEEN 0 AND 20160",
            name=op.f("ck_crm_activities_remind_minutes_before_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_crm_activities_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id", "contact_id"],
            [
                "customer_contacts.organization_id",
                "customer_contacts.customer_id",
                "customer_contacts.id",
            ],
            name=op.f("fk_crm_activities_organization_id_customer_id_contact_id_customer_contacts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.customer_id", "opportunities.id"],
            name=op.f("fk_crm_activities_organization_id_customer_id_opportunity_id_opportunities"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_crm_activities_organization_id_customer_id_customers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "lead_id"],
            ["leads.organization_id", "leads.id"],
            name=op.f("fk_crm_activities_organization_id_lead_id_leads"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_crm_activities_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_crm_activities_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_crm_activities_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_crm_activities")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_crm_activities_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_crm_activities_organization_id_contact_id"),
        "crm_activities",
        ["organization_id", "contact_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_crm_activities_organization_id_customer_id_scheduled_at"),
        "crm_activities",
        ["organization_id", "customer_id", "scheduled_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_crm_activities_organization_id_lead_id_scheduled_at"),
        "crm_activities",
        ["organization_id", "lead_id", "scheduled_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_crm_activities_organization_id_opportunity_id_scheduled_at"),
        "crm_activities",
        ["organization_id", "opportunity_id", "scheduled_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_crm_activities_organization_id_owner_user_id_status_scheduled_at"),
        "crm_activities",
        ["organization_id", "owner_user_id", "status", "scheduled_at"],
        unique=False,
    )
    op.create_index(
        "ix_crm_activities_to_remind_of",
        "crm_activities",
        ["scheduled_at"],
        unique=False,
        postgresql_where=sa.text("status = 'planned' AND remind_minutes_before IS NOT NULL"),
    )
    op.create_table(
        "opportunity_stage_changes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("opportunity_id", sa.Uuid(), nullable=False),
        sa.Column("from_stage_id", sa.Uuid(), nullable=True),
        sa.Column("to_stage_id", sa.Uuid(), nullable=False),
        sa.Column("note", sa.String(length=1000), nullable=True),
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
            "from_stage_id <> to_stage_id", name=op.f("ck_opportunity_stage_changes_another_stage")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_opportunity_stage_changes_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "from_stage_id"],
            ["pipeline_stages.organization_id", "pipeline_stages.id"],
            name=op.f("fk_opportunity_stage_changes_organization_id_from_stage_id_pipeline_stages"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.id"],
            name=op.f("fk_opportunity_stage_changes_organization_id_opportunity_id_opportunities"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "to_stage_id"],
            ["pipeline_stages.organization_id", "pipeline_stages.id"],
            name=op.f("fk_opportunity_stage_changes_organization_id_to_stage_id_pipeline_stages"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_opportunity_stage_changes_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_opportunity_stage_changes_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_opportunity_stage_changes")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_opportunity_stage_changes_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_opportunity_stage_changes_organization_id_from_stage_id"),
        "opportunity_stage_changes",
        ["organization_id", "from_stage_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunity_stage_changes_organization_id_opportunity_id_created_at"),
        "opportunity_stage_changes",
        ["organization_id", "opportunity_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_opportunity_stage_changes_organization_id_to_stage_id"),
        "opportunity_stage_changes",
        ["organization_id", "to_stage_id"],
        unique=False,
    )
    _seed()
    _set_up_pipelines()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_index(
        op.f("ix_opportunity_stage_changes_organization_id_to_stage_id"),
        table_name="opportunity_stage_changes",
    )
    op.drop_index(
        op.f("ix_opportunity_stage_changes_organization_id_opportunity_id_created_at"),
        table_name="opportunity_stage_changes",
    )
    op.drop_index(
        op.f("ix_opportunity_stage_changes_organization_id_from_stage_id"),
        table_name="opportunity_stage_changes",
    )
    op.drop_table("opportunity_stage_changes")
    op.drop_index(
        "ix_crm_activities_to_remind_of",
        table_name="crm_activities",
        postgresql_where=sa.text("status = 'planned' AND remind_minutes_before IS NOT NULL"),
    )
    op.drop_index(
        op.f("ix_crm_activities_organization_id_owner_user_id_status_scheduled_at"),
        table_name="crm_activities",
    )
    op.drop_index(
        op.f("ix_crm_activities_organization_id_opportunity_id_scheduled_at"),
        table_name="crm_activities",
    )
    op.drop_index(
        op.f("ix_crm_activities_organization_id_lead_id_scheduled_at"), table_name="crm_activities"
    )
    op.drop_index(
        op.f("ix_crm_activities_organization_id_customer_id_scheduled_at"),
        table_name="crm_activities",
    )
    op.drop_index(op.f("ix_crm_activities_organization_id_contact_id"), table_name="crm_activities")
    op.drop_table("crm_activities")
    op.drop_index(
        op.f("ix_opportunities_search_text"),
        table_name="opportunities",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(
        op.f("ix_opportunities_organization_id_stage_id_expected_close_on"),
        table_name="opportunities",
    )
    op.drop_index(op.f("ix_opportunities_organization_id_source_id"), table_name="opportunities")
    op.drop_index(
        op.f("ix_opportunities_organization_id_owner_user_id_outcome"), table_name="opportunities"
    )
    op.drop_index(
        op.f("ix_opportunities_organization_id_lost_reason_id"), table_name="opportunities"
    )
    op.drop_index(
        op.f("ix_opportunities_organization_id_customer_id_contact_id"), table_name="opportunities"
    )
    op.drop_table("opportunities")
    op.drop_index(
        op.f("ix_customer_ratings_organization_id_customer_id_rated_on"),
        table_name="customer_ratings",
    )
    op.drop_index(
        op.f("ix_customer_ratings_organization_id_contact_id"), table_name="customer_ratings"
    )
    op.drop_table("customer_ratings")
    op.drop_index(
        op.f("ix_leads_search_text"),
        table_name="leads",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_leads_organization_id_source_id"), table_name="leads")
    op.drop_index(op.f("ix_leads_organization_id_owner_user_id_status"), table_name="leads")
    op.drop_index(op.f("ix_leads_organization_id_customer_id"), table_name="leads")
    op.drop_table("leads")
    op.drop_index(
        "uq_customer_contacts_primary",
        table_name="customer_contacts",
        postgresql_where=sa.text("is_primary"),
    )
    op.drop_table("customer_contacts")
    op.drop_index(
        op.f("ix_customers_search_text"),
        table_name="customers",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_customers_organization_id_segment_id"), table_name="customers")
    op.drop_index(op.f("ix_customers_organization_id_owner_user_id"), table_name="customers")
    op.drop_table("customers")
    op.drop_table("pipeline_stages")
    op.drop_table("lost_reasons")
    op.drop_table("lead_sources")
    op.drop_table("customer_segments")
