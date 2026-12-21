"""add tenders

Revision ID: ee84ac88b08e
Revises: 3db36d98ec2e
Create Date: 2026-12-20 10:55:06.283674+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "ee84ac88b08e"
down_revision: str | Sequence[str] | None = "3db36d98ec2e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "tenders.view": ("View tenders", "عرض المناقصات"),
    "tenders.create": ("Open tenders", "فتح المناقصات"),
    "tenders.update": (
        "Change tenders and their deadlines and offers, decline them, and write down their"
        " cancellation",
        "تعديل المناقصات ومواعيدها وعروضها، والاعتذار عنها، وتسجيل إلغائها",
    ),
    "tenders.delete": (
        "Delete open tenders entered by mistake",
        "حذف المناقصات المفتوحة المسجّلة بالخطأ",
    ),
    "tenders.submit": (
        "Hand tenders in, and write down whether they were won",
        "تقديم المناقصات وتسجيل نتيجتها",
    ),
    "tenders.documents.manage": (
        "Link documents to tenders and take them off",
        "ربط المستندات بالمناقصات وإزالتها",
    ),
}
_VIEW = ("tenders.view",)
_DECIDE = ("tenders.view", "tenders.submit")
# As in the role matrix (PERMISSIONS §6.3): "A" is handing a tender in (D-129).
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", _DECIDE),
    ("auditor", "all", _VIEW),
    ("general_manager", "organization", _DECIDE),
    ("finance_manager", "organization", _VIEW),
    ("department_manager", "department", _VIEW),
    ("sales_manager", "organization", tuple(_PERMISSIONS)),
    (
        "sales_engineer",
        "team",
        ("tenders.view", "tenders.create", "tenders.update", "tenders.documents.manage"),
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
    # A tender's quotation is its issuer's: the foreign key needs this first. Its index serves the
    # lookups by customer, so the one on (organization_id, customer_id) goes.
    op.drop_index(op.f("ix_quotations_organization_id_customer_id"), table_name="quotations")
    op.create_unique_constraint(
        op.f("uq_quotations_organization_id_customer_id_id"),
        "quotations",
        ["organization_id", "customer_id", "id"],
    )
    op.create_table(
        "tenders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("opportunity_id", sa.Uuid(), nullable=True),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column("estimated_value", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("submission_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "needs_technical_offer", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "needs_commercial_offer", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column("quotation_id", sa.Uuid(), nullable=True),
        sa.Column("technical_link_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("submitted_revision_no", sa.SmallInteger(), nullable=True),
        sa.Column("outcome_on", sa.Date(), nullable=True),
        sa.Column("outcome_note", sa.String(length=1000), nullable=True),
        sa.Column("awarded_value", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(title, '') || ' ' || coalesce(reference, ''))",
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
            "(status = 'awarded') = (awarded_value IS NOT NULL)",
            name=op.f("ck_tenders_awarded_has_value"),
        ),
        sa.CheckConstraint(
            "(status IN ('awarded', 'cancelled', 'declined', 'lost')) = (outcome_on IS NOT NULL)",
            name=op.f("ck_tenders_closed_has_day"),
        ),
        sa.CheckConstraint(
            "kind IN ('rfq', 'rfp', 'public_tender', 'private_tender')",
            name=op.f("ck_tenders_kind"),
        ),
        sa.CheckConstraint(
            "status IN ('open', 'submitted', 'awarded', 'lost', 'declined', 'cancelled')",
            name=op.f("ck_tenders_status"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('awarded', 'lost', 'submitted') OR submitted_at IS NOT NULL",
            name=op.f("ck_tenders_handed_in_has_time"),
        ),
        sa.CheckConstraint(
            "submitted_at IS NULL OR status IN ('awarded', 'cancelled', 'lost', 'submitted')",
            name=op.f("ck_tenders_unsubmitted_has_no_time"),
        ),
        sa.CheckConstraint(
            "awarded_value >= 0", name=op.f("ck_tenders_awarded_value_not_negative")
        ),
        sa.CheckConstraint(
            "char_length(description) <= 4000", name=op.f("ck_tenders_description_length")
        ),
        sa.CheckConstraint(
            "estimated_value >= 0", name=op.f("ck_tenders_estimated_value_not_negative")
        ),
        sa.CheckConstraint(
            "needs_technical_offer OR needs_commercial_offer",
            name=op.f("ck_tenders_asks_for_an_offer"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_tenders_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"], ["currencies.code"], name=op.f("fk_tenders_currency_code_currencies")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id", "opportunity_id"],
            ["opportunities.organization_id", "opportunities.customer_id", "opportunities.id"],
            name=op.f("fk_tenders_organization_id_customer_id_opportunity_id_opportunities"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id", "quotation_id"],
            ["quotations.organization_id", "quotations.customer_id", "quotations.id"],
            name=op.f("fk_tenders_organization_id_customer_id_quotation_id_quotations"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_tenders_organization_id_customer_id_customers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "technical_link_id"],
            ["document_links.organization_id", "document_links.id"],
            name=op.f("fk_tenders_organization_id_technical_link_id_document_links"),
            ondelete="SET NULL (technical_link_id)",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_tenders_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_tenders_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_tenders_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tenders")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_tenders_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_tenders_organization_id_number")
        ),
    )
    op.create_index(op.f("ix_tenders_currency_code"), "tenders", ["currency_code"], unique=False)
    op.create_index(
        op.f("ix_tenders_organization_id_customer_id_opportunity_id"),
        "tenders",
        ["organization_id", "customer_id", "opportunity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tenders_organization_id_owner_user_id_status"),
        "tenders",
        ["organization_id", "owner_user_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tenders_organization_id_submission_due_at"),
        "tenders",
        ["organization_id", "submission_due_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tenders_organization_id_technical_link_id"),
        "tenders",
        ["organization_id", "technical_link_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tenders_search_text"),
        "tenders",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_index(
        "uq_tenders_quotation",
        "tenders",
        ["organization_id", "quotation_id"],
        unique=True,
        postgresql_where=sa.text("quotation_id IS NOT NULL"),
    )
    op.create_table(
        "tender_deadlines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("tender_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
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
            "kind <> 'other' OR title IS NOT NULL", name=op.f("ck_tender_deadlines_other_has_title")
        ),
        sa.CheckConstraint(
            "kind IN ('site_visit', 'clarifications', 'submission', 'bid_opening', 'other')",
            name=op.f("ck_tender_deadlines_kind"),
        ),
        sa.CheckConstraint(
            "remind_minutes_before BETWEEN 0 AND 40320",
            name=op.f("ck_tender_deadlines_remind_minutes_before_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_tender_deadlines_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "tender_id"],
            ["tenders.organization_id", "tenders.id"],
            name=op.f("fk_tender_deadlines_organization_id_tender_id_tenders"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_tender_deadlines_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_tender_deadlines_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tender_deadlines")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_tender_deadlines_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_tender_deadlines_organization_id_due_at"),
        "tender_deadlines",
        ["organization_id", "due_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tender_deadlines_organization_id_tender_id_due_at"),
        "tender_deadlines",
        ["organization_id", "tender_id", "due_at"],
        unique=False,
    )
    op.create_index(
        "ix_tender_deadlines_to_remind_of",
        "tender_deadlines",
        ["due_at"],
        unique=False,
        postgresql_where=sa.text("remind_minutes_before IS NOT NULL"),
    )
    op.create_index(
        "uq_tender_deadlines_submission",
        "tender_deadlines",
        ["organization_id", "tender_id"],
        unique=True,
        postgresql_where=sa.text("kind = 'submission'"),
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
        "uq_tender_deadlines_submission",
        table_name="tender_deadlines",
        postgresql_where=sa.text("kind = 'submission'"),
    )
    op.drop_index(
        "ix_tender_deadlines_to_remind_of",
        table_name="tender_deadlines",
        postgresql_where=sa.text("remind_minutes_before IS NOT NULL"),
    )
    op.drop_index(
        op.f("ix_tender_deadlines_organization_id_tender_id_due_at"), table_name="tender_deadlines"
    )
    op.drop_index(op.f("ix_tender_deadlines_organization_id_due_at"), table_name="tender_deadlines")
    op.drop_table("tender_deadlines")
    op.drop_index(
        "uq_tenders_quotation",
        table_name="tenders",
        postgresql_where=sa.text("quotation_id IS NOT NULL"),
    )
    op.drop_index(
        op.f("ix_tenders_search_text"),
        table_name="tenders",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_tenders_organization_id_technical_link_id"), table_name="tenders")
    op.drop_index(op.f("ix_tenders_organization_id_submission_due_at"), table_name="tenders")
    op.drop_index(op.f("ix_tenders_organization_id_owner_user_id_status"), table_name="tenders")
    op.drop_index(
        op.f("ix_tenders_organization_id_customer_id_opportunity_id"), table_name="tenders"
    )
    op.drop_index(op.f("ix_tenders_currency_code"), table_name="tenders")
    op.drop_table("tenders")
    op.drop_constraint(
        op.f("uq_quotations_organization_id_customer_id_id"), "quotations", type_="unique"
    )
    op.create_index(
        op.f("ix_quotations_organization_id_customer_id"),
        "quotations",
        ["organization_id", "customer_id"],
        unique=False,
    )
