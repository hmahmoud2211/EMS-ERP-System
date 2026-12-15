"""Add the ledger: accounts, journals, fiscal years, exchange rates, and entries (P2-09, D-095).

- Triggers keep the ledger's rules whatever writes to it (ACCOUNTING_RULES §1). An entry starts as
  a draft. Posting it needs an open period for its date, at least two lines, and equal sides. From
  then on it changes only to `reversed`, and its lines never.
- Seeds the module's permissions with their template grants (PERMISSIONS §5.1). The data is a
  snapshot: it never imports application code. No account, journal, or rate is built in.

Revision ID: 4711bdc13a19
Revises: e4a1b7c05d32
Create Date: 2026-12-15 21:30:00.000000+00:00
"""

import uuid

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "4711bdc13a19"
down_revision: str | Sequence[str] | None = "e4a1b7c05d32"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic, sensitive). None has a data scope of its own.
_PERMISSIONS = {
    "finance.view": (
        "View finance: journals, fiscal years, exchange rates, partners, and the settings",
        "عرض المالية: دفاتر اليومية والسنوات المالية وأسعار الصرف والأطراف والإعدادات",
        False,
    ),
    "finance.accounts.view": (
        "View the chart of accounts and what each account role stands for",
        "عرض دليل الحسابات والحساب الذي يمثله كل دور",
        False,
    ),
    "finance.accounts.manage": (
        "Manage the chart of accounts, the account roles, and the journals",
        "إدارة دليل الحسابات وأدوار الحسابات ودفاتر اليومية",
        False,
    ),
    "finance.fiscal_years.manage": (
        "Create fiscal years, and delete unused ones",
        "إنشاء السنوات المالية وحذف غير المستخدم منها",
        False,
    ),
    "finance.periods.lock": (
        "Lock and unlock accounting periods",
        "قفل الفترات المحاسبية وفتحها",
        True,
    ),
    "finance.exchange_rates.manage": (
        "Enter exchange rates to the base currency",
        "إدخال أسعار الصرف مقابل العملة الأساسية",
        False,
    ),
    "finance.journal_entries.view": (
        "View journal entries",
        "عرض قيود اليومية",
        False,
    ),
    "finance.journal_entries.create": (
        "Prepare manual journal entries",
        "إعداد قيود اليومية اليدوية",
        False,
    ),
    "finance.journal_entries.post": (
        "Post journal entries to the ledger",
        "ترحيل قيود اليومية إلى دفتر الأستاذ",
        False,
    ),
    "finance.journal_entries.reverse": (
        "Reverse posted journal entries",
        "عكس قيود اليومية المرحّلة",
        False,
    ),
    "finance.analytic_accounts.view": (
        "View analytic accounts",
        "عرض الحسابات التحليلية",
        False,
    ),
    "finance.settings.manage": (
        "Change the finance settings, such as the dual-control amount",
        "تغيير إعدادات المالية، مثل حد الرقابة المزدوجة",
        True,
    ),
}
_READS = (
    "finance.view",
    "finance.accounts.view",
    "finance.analytic_accounts.view",
    "finance.journal_entries.view",
)
# (template, data scope, codes)
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", _READS),
    ("auditor", "all", _READS),
    ("general_manager", "organization", _READS),
    (
        "finance_manager",
        "organization",
        tuple(code for code in _PERMISSIONS if code != "finance.settings.manage"),
    ),
    (
        "accountant",
        "organization",
        (
            *_READS,
            "finance.journal_entries.create",
            "finance.journal_entries.post",
            "finance.exchange_rates.manage",
        ),
    ),
)

# A refusal is a defect in the code that asked: the services check everything first.
_GUARD_ENTRIES = """
CREATE FUNCTION journal_entries_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    lines record;
    bookkeeping CONSTANT text[] := ARRAY['status', 'version', 'updated_at', 'updated_by_id'];
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status <> 'draft' THEN
            RAISE EXCEPTION 'a journal entry starts as a draft' USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END IF;
    IF OLD.status = 'draft' THEN
        IF TG_OP = 'DELETE' THEN
            RETURN OLD;
        END IF;
        IF NEW.status = 'reversed' THEN
            RAISE EXCEPTION 'only a posted journal entry can be reversed'
                USING ERRCODE = 'check_violation';
        END IF;
        IF NEW.status = 'posted' THEN
            PERFORM 1 FROM accounting_periods
                WHERE organization_id = NEW.organization_id AND id = NEW.accounting_period_id
                AND status = 'open' AND NEW.entry_date BETWEEN start_date AND end_date
                FOR SHARE;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'the period of a journal entry must be open and hold its date'
                    USING ERRCODE = 'check_violation';
            END IF;
            SELECT count(*) AS written, count(debit) AS converted,
                sum(debit) AS debits, sum(credit) AS credits INTO lines
                FROM journal_lines
                WHERE organization_id = NEW.organization_id AND journal_entry_id = NEW.id;
            IF lines.written < 2 OR lines.converted < lines.written
                OR lines.debits <> lines.credits OR lines.debits <> NEW.total THEN
                RAISE EXCEPTION 'a posted journal entry must balance'
                    USING ERRCODE = 'check_violation';
            END IF;
        END IF;
        RETURN NEW;
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.status = 'posted' AND NEW.status = 'reversed'
        AND to_jsonb(NEW) - bookkeeping = to_jsonb(OLD) - bookkeeping
        AND EXISTS (SELECT FROM journal_entries
            WHERE organization_id = OLD.organization_id AND reversal_of_id = OLD.id) THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'a posted journal entry never changes: reverse it'
        USING ERRCODE = 'insufficient_privilege';
END
$$
"""
# An entry that is gone was a draft, and its lines go with it.
_GUARD_LINES = """
CREATE FUNCTION journal_lines_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP <> 'INSERT' THEN
        PERFORM 1 FROM journal_entries WHERE id = OLD.journal_entry_id AND status <> 'draft'
            FOR SHARE;
        IF FOUND THEN
            RAISE EXCEPTION 'the lines of a posted journal entry never change'
                USING ERRCODE = 'insufficient_privilege';
        END IF;
    END IF;
    IF TG_OP <> 'DELETE' THEN
        PERFORM 1 FROM journal_entries WHERE id = NEW.journal_entry_id AND status = 'draft'
            FOR SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'only a draft journal entry takes lines'
                USING ERRCODE = 'insufficient_privilege';
        END IF;
        RETURN NEW;
    END IF;
    RETURN OLD;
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
    sa.column("description_en", sa.Text),
    sa.column("description_ar", sa.Text),
    sa.column("is_sensitive", sa.Boolean),
    sa.column("scope_applicable", sa.Boolean),
)
_role_permissions = sa.table(
    "role_permissions",
    sa.column("role_id", sa.Uuid),
    sa.column("permission_id", sa.Uuid),
    sa.column("data_scope", sa.String),
)


def _guard() -> None:
    op.execute(_GUARD_ENTRIES)
    op.execute(_GUARD_LINES)
    for table in ("journal_entries", "journal_lines"):
        op.execute(
            f"CREATE TRIGGER {table}_guard BEFORE INSERT OR UPDATE OR DELETE ON {table} "
            f"FOR EACH ROW EXECUTE FUNCTION {table}_guard()"
        )
        op.execute(
            f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
        )


def _seed() -> None:
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {row.code: row.id for row in op.get_bind().execute(templates)}
    ids = {code: uuid.uuid7() for code in _PERMISSIONS}
    permissions = []
    for code, (english, arabic, sensitive) in _PERMISSIONS.items():
        _, *middle, action = code.split(".")
        permissions.append(
            {
                "id": ids[code],
                "code": code,
                "module_id": "finance",
                "resource": middle[0] if middle else None,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": sensitive,
                "scope_applicable": False,
            }
        )
    op.bulk_insert(_permissions, permissions)
    op.bulk_insert(
        _role_permissions,
        [
            {"role_id": roles[template], "permission_id": ids[code], "data_scope": scope}
            for template, scope, codes in _GRANTS
            for code in codes
        ],
    )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        "accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("account_type", sa.String(length=20), nullable=False),
        sa.Column("subtype", sa.String(length=40), nullable=True),
        sa.Column("is_postable", sa.Boolean(), nullable=False),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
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
            "account_type IN ('asset', 'liability', 'equity', 'income', 'expense')",
            name=op.f("ck_accounts_account_type"),
        ),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_accounts_status")),
        sa.CheckConstraint(
            "subtype IS NULL OR (account_type = 'asset' AND subtype IN ('receivable', 'bank', 'cash', 'inventory', 'work_in_progress', 'fixed_asset', 'accumulated_depreciation', 'tax_receivable', 'other_asset')) OR (account_type = 'liability' AND subtype IN ('payable', 'customer_advance', 'tax_payable', 'payroll_payable', 'loan', 'other_liability')) OR (account_type = 'equity' AND subtype IN ('capital', 'retained_earnings', 'opening_balance', 'other_equity')) OR (account_type = 'income' AND subtype IN ('revenue', 'other_income')) OR (account_type = 'expense' AND subtype IN ('cost_of_sales', 'operating_expense', 'payroll_expense', 'depreciation', 'other_expense'))",
            name=op.f("ck_accounts_subtype_fits_type"),
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_accounts_name_present")
        ),
        sa.CheckConstraint("parent_id <> id", name=op.f("ck_accounts_not_own_parent")),
        sa.CheckConstraint(
            "subtype IS NOT NULL OR NOT is_postable", name=op.f("ck_accounts_postable_has_subtype")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_accounts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_accounts_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "parent_id"],
            ["accounts.organization_id", "accounts.id"],
            name=op.f("fk_accounts_organization_id_parent_id_accounts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_accounts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_accounts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_accounts")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_accounts_organization_id_code")
        ),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_accounts_organization_id_id")),
    )
    op.create_index(
        op.f("ix_accounts_organization_id_parent_id"),
        "accounts",
        ["organization_id", "parent_id"],
        unique=False,
    )
    op.create_index(
        "ix_accounts_path",
        "accounts",
        ["path"],
        unique=False,
        postgresql_ops={"path": "text_pattern_ops"},
    )
    op.create_table(
        "analytic_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("source_type", sa.String(length=100), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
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
            "source_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_analytic_accounts_source_type_format"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'inactive')", name=op.f("ck_analytic_accounts_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_analytic_accounts_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_analytic_accounts_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytic_accounts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_analytic_accounts_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "source_type",
            "source_id",
            name=op.f("uq_analytic_accounts_organization_id_source_type_source_id"),
        ),
    )
    op.create_index(
        op.f("ix_analytic_accounts_organization_id_code"),
        "analytic_accounts",
        ["organization_id", "code"],
        unique=False,
    )
    op.create_table(
        "exchange_rates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column("rate_date", sa.Date(), nullable=False),
        sa.Column("rate", sa.Numeric(precision=18, scale=8), nullable=False),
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
        sa.CheckConstraint("rate > 0", name=op.f("ck_exchange_rates_rate_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_exchange_rates_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_exchange_rates_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_exchange_rates_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_exchange_rates_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exchange_rates")),
        sa.UniqueConstraint(
            "organization_id",
            "currency_code",
            "rate_date",
            name=op.f("uq_exchange_rates_organization_id_currency_code_rate_date"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_exchange_rates_organization_id_id")
        ),
    )
    op.create_table(
        "finance_partners",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("partner_kind", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("source_type", sa.String(length=100), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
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
            "partner_kind IN ('customer', 'supplier', 'employee')",
            name=op.f("ck_finance_partners_partner_kind"),
        ),
        sa.CheckConstraint(
            "source_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_finance_partners_source_type_format"),
        ),
        sa.CheckConstraint(
            "status IN ('active', 'inactive')", name=op.f("ck_finance_partners_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_finance_partners_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_finance_partners_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_finance_partners")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_finance_partners_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "partner_kind",
            "source_type",
            "source_id",
            name=op.f("uq_finance_partners_organization_id_partner_kind_source_type_source_id"),
        ),
    )
    op.create_table(
        "finance_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("dual_control_threshold", sa.Numeric(precision=19, scale=4), nullable=True),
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
            "dual_control_threshold >= 0", name=op.f("ck_finance_settings_threshold_not_negative")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_finance_settings_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_finance_settings_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_finance_settings_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_finance_settings")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_finance_settings_organization_id_id")
        ),
        sa.UniqueConstraint("organization_id", name=op.f("uq_finance_settings_organization_id")),
    )
    op.create_table(
        "fiscal_years",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=20), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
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
        postgresql.ExcludeConstraint(
            (sa.literal_column("organization_id"), "="),
            (sa.text("daterange(start_date, end_date, '[]')"), "&&"),
            using="gist",
            name="ex_fiscal_years_no_overlap",
        ),
        sa.CheckConstraint("end_date > start_date", name=op.f("ck_fiscal_years_dates_in_order")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_fiscal_years_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_fiscal_years_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_fiscal_years_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_fiscal_years")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_fiscal_years_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "name", name=op.f("uq_fiscal_years_organization_id_name")
        ),
    )
    op.create_table(
        "journals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("journal_type", sa.String(length=20), nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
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
            "NOT is_default OR status = 'active'", name=op.f("ck_journals_default_is_active")
        ),
        sa.CheckConstraint(
            "journal_type IN ('general', 'sales', 'purchase', 'cash', 'bank', 'payroll', 'inventory', 'depreciation')",
            name=op.f("ck_journals_journal_type"),
        ),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_journals_status")),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_journals_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_journals_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_journals_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_journals_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_journals")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_journals_organization_id_code")
        ),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_journals_organization_id_id")),
    )
    op.create_index(
        "uq_journals_default",
        "journals",
        ["organization_id", "journal_type"],
        unique=True,
        postgresql_where=sa.text("is_default"),
    )
    op.create_table(
        "account_roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=40), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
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
            "role IN ('receivable', 'retention_receivable', 'customer_advances', 'payable', 'grni', 'inventory', 'project_cost', 'wip', 'revenue_projects', 'revenue_services', 'revenue_products', 'input_tax', 'output_tax', 'salary_expense', 'net_pay_payable', 'payroll_tax_payable', 'social_insurance_payable', 'employee_loans', 'employee_payable', 'bank', 'cash', 'petty_cash', 'fx_gain', 'fx_loss', 'rounding', 'price_variance', 'inventory_adjustment', 'depreciation_expense', 'accumulated_depreciation', 'fixed_assets', 'opening_balance_equity')",
            name=op.f("ck_account_roles_role"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_account_roles_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "account_id"],
            ["accounts.organization_id", "accounts.id"],
            name=op.f("fk_account_roles_organization_id_account_id_accounts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_account_roles_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_account_roles_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account_roles")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_account_roles_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "role", name=op.f("uq_account_roles_organization_id_role")
        ),
    )
    op.create_index(
        op.f("ix_account_roles_organization_id_account_id"),
        "account_roles",
        ["organization_id", "account_id"],
        unique=False,
    )
    op.create_table(
        "accounting_periods",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("fiscal_year_id", sa.Uuid(), nullable=False),
        sa.Column("period_no", sa.SmallInteger(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("locked_by_id", sa.Uuid(), nullable=True),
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
            (sa.literal_column("organization_id"), "="),
            (sa.text("daterange(start_date, end_date, '[]')"), "&&"),
            using="gist",
            name="ex_accounting_periods_no_overlap",
        ),
        sa.CheckConstraint(
            "status = 'open' OR locked_at IS NOT NULL",
            name=op.f("ck_accounting_periods_lock_recorded"),
        ),
        sa.CheckConstraint(
            "status IN ('open', 'locked', 'closed')", name=op.f("ck_accounting_periods_status")
        ),
        sa.CheckConstraint(
            "end_date >= start_date", name=op.f("ck_accounting_periods_dates_in_order")
        ),
        sa.CheckConstraint(
            "period_no BETWEEN 1 AND 12", name=op.f("ck_accounting_periods_period_no_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_accounting_periods_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["locked_by_id"], ["users.id"], name=op.f("fk_accounting_periods_locked_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "fiscal_year_id"],
            ["fiscal_years.organization_id", "fiscal_years.id"],
            name=op.f("fk_accounting_periods_organization_id_fiscal_year_id_fiscal_years"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_accounting_periods_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_accounting_periods_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_accounting_periods")),
        sa.UniqueConstraint(
            "fiscal_year_id",
            "period_no",
            name=op.f("uq_accounting_periods_fiscal_year_id_period_no"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_accounting_periods_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_accounting_periods_organization_id_fiscal_year_id"),
        "accounting_periods",
        ["organization_id", "fiscal_year_id"],
        unique=False,
    )
    op.create_table(
        "journal_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("journal_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=80), nullable=True),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("accounting_period_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("posting_kind", sa.String(length=50), nullable=False),
        sa.Column("source_type", sa.String(length=100), nullable=True),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("reversal_of_id", sa.Uuid(), nullable=True),
        sa.Column("total", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("prepared_by_id", sa.Uuid(), nullable=True),
        sa.Column("posted_by_id", sa.Uuid(), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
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
            "CASE WHEN status = 'draft' THEN num_nonnulls(number, accounting_period_id, total, posted_at, posted_by_id) = 0 ELSE num_nulls(number, accounting_period_id, total, posted_at) = 0 END",
            name=op.f("ck_journal_entries_posted_is_complete"),
        ),
        sa.CheckConstraint(
            "source_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_journal_entries_source_type_format"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'posted', 'reversed')", name=op.f("ck_journal_entries_status")
        ),
        sa.CheckConstraint(
            "(source_type IS NULL) = (source_id IS NULL)",
            name=op.f("ck_journal_entries_source_complete"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_journal_entries_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "accounting_period_id"],
            ["accounting_periods.organization_id", "accounting_periods.id"],
            name=op.f("fk_journal_entries_organization_id_accounting_period_id_accounting_periods"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "journal_id"],
            ["journals.organization_id", "journals.id"],
            name=op.f("fk_journal_entries_organization_id_journal_id_journals"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "reversal_of_id"],
            ["journal_entries.organization_id", "journal_entries.id"],
            name=op.f("fk_journal_entries_organization_id_reversal_of_id_journal_entries"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_journal_entries_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["posted_by_id"], ["users.id"], name=op.f("fk_journal_entries_posted_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["prepared_by_id"], ["users.id"], name=op.f("fk_journal_entries_prepared_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_journal_entries_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_journal_entries")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_journal_entries_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_journal_entries_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_journal_entries_organization_id_accounting_period_id"),
        "journal_entries",
        ["organization_id", "accounting_period_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_journal_entries_organization_id_entry_date"),
        "journal_entries",
        ["organization_id", "entry_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_journal_entries_organization_id_journal_id"),
        "journal_entries",
        ["organization_id", "journal_id"],
        unique=False,
    )
    op.create_index(
        "uq_journal_entries_posting",
        "journal_entries",
        ["organization_id", "source_type", "source_id", "posting_kind"],
        unique=True,
        postgresql_where=sa.text("status = 'posted' AND source_id IS NOT NULL"),
    )
    op.create_index(
        "uq_journal_entries_reversal_of",
        "journal_entries",
        ["organization_id", "reversal_of_id"],
        unique=True,
        postgresql_where=sa.text("reversal_of_id IS NOT NULL"),
    )
    op.create_table(
        "journal_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("journal_entry_id", sa.Uuid(), nullable=False),
        sa.Column("line_no", sa.SmallInteger(), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=False),
        sa.Column("amount_currency", sa.Numeric(precision=19, scale=4), nullable=False),
        sa.Column("exchange_rate", sa.Numeric(precision=18, scale=8), nullable=True),
        sa.Column("debit", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("credit", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("cost_center_id", sa.Uuid(), nullable=True),
        sa.Column("analytic_account_id", sa.Uuid(), nullable=True),
        sa.Column("finance_partner_id", sa.Uuid(), nullable=True),
        sa.Column("description", sa.String(length=300), nullable=True),
        sa.CheckConstraint("amount_currency <> 0", name=op.f("ck_journal_lines_amount_not_zero")),
        sa.CheckConstraint("exchange_rate > 0", name=op.f("ck_journal_lines_rate_positive")),
        sa.CheckConstraint(
            "num_nulls(exchange_rate, debit, credit) = 3 OR (num_nulls(exchange_rate, debit, credit) = 0 AND debit >= 0 AND credit >= 0 AND CASE WHEN amount_currency > 0 THEN credit = 0 ELSE debit = 0 END)",
            name=op.f("ck_journal_lines_one_side"),
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_journal_lines_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "account_id"],
            ["accounts.organization_id", "accounts.id"],
            name=op.f("fk_journal_lines_organization_id_account_id_accounts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "analytic_account_id"],
            ["analytic_accounts.organization_id", "analytic_accounts.id"],
            name=op.f("fk_journal_lines_organization_id_analytic_account_id_analytic_accounts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "cost_center_id"],
            ["cost_centers.organization_id", "cost_centers.id"],
            name=op.f("fk_journal_lines_organization_id_cost_center_id_cost_centers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "finance_partner_id"],
            ["finance_partners.organization_id", "finance_partners.id"],
            name=op.f("fk_journal_lines_organization_id_finance_partner_id_finance_partners"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "journal_entry_id"],
            ["journal_entries.organization_id", "journal_entries.id"],
            name=op.f("fk_journal_lines_organization_id_journal_entry_id_journal_entries"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_journal_lines_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_journal_lines")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_journal_lines_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "journal_entry_id",
            "line_no",
            name=op.f("uq_journal_lines_organization_id_journal_entry_id_line_no"),
        ),
    )
    op.create_index(
        op.f("ix_journal_lines_organization_id_account_id"),
        "journal_lines",
        ["organization_id", "account_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_journal_lines_organization_id_analytic_account_id"),
        "journal_lines",
        ["organization_id", "analytic_account_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_journal_lines_organization_id_cost_center_id"),
        "journal_lines",
        ["organization_id", "cost_center_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_journal_lines_organization_id_finance_partner_id"),
        "journal_lines",
        ["organization_id", "finance_partner_id"],
        unique=False,
    )
    _guard()
    _seed()


def downgrade() -> None:
    """The extension stays: something else in the database may use it by then."""
    for statement in (
        "DELETE FROM role_permissions WHERE permission_id IN"
        " (SELECT id FROM permissions WHERE module_id = 'finance')",
        "DELETE FROM permissions WHERE module_id = 'finance'",
    ):
        op.execute(statement)
    op.drop_index(
        op.f("ix_journal_lines_organization_id_finance_partner_id"), table_name="journal_lines"
    )
    op.drop_index(
        op.f("ix_journal_lines_organization_id_cost_center_id"), table_name="journal_lines"
    )
    op.drop_index(
        op.f("ix_journal_lines_organization_id_analytic_account_id"), table_name="journal_lines"
    )
    op.drop_index(op.f("ix_journal_lines_organization_id_account_id"), table_name="journal_lines")
    op.drop_table("journal_lines")
    op.drop_index(
        "uq_journal_entries_reversal_of",
        table_name="journal_entries",
        postgresql_where=sa.text("reversal_of_id IS NOT NULL"),
    )
    op.drop_index(
        "uq_journal_entries_posting",
        table_name="journal_entries",
        postgresql_where=sa.text("status = 'posted' AND source_id IS NOT NULL"),
    )
    op.drop_index(
        op.f("ix_journal_entries_organization_id_journal_id"), table_name="journal_entries"
    )
    op.drop_index(
        op.f("ix_journal_entries_organization_id_entry_date"), table_name="journal_entries"
    )
    op.drop_index(
        op.f("ix_journal_entries_organization_id_accounting_period_id"),
        table_name="journal_entries",
    )
    op.drop_table("journal_entries")
    op.drop_index(
        op.f("ix_accounting_periods_organization_id_fiscal_year_id"),
        table_name="accounting_periods",
    )
    op.drop_table("accounting_periods")
    op.drop_index(op.f("ix_account_roles_organization_id_account_id"), table_name="account_roles")
    op.drop_table("account_roles")
    op.drop_index(
        "uq_journals_default", table_name="journals", postgresql_where=sa.text("is_default")
    )
    op.drop_table("journals")
    op.drop_table("fiscal_years")
    op.drop_table("finance_settings")
    op.drop_table("finance_partners")
    op.drop_table("exchange_rates")
    op.drop_index(op.f("ix_analytic_accounts_organization_id_code"), table_name="analytic_accounts")
    op.drop_table("analytic_accounts")
    op.drop_index(
        "ix_accounts_path", table_name="accounts", postgresql_ops={"path": "text_pattern_ops"}
    )
    op.drop_index(op.f("ix_accounts_organization_id_parent_id"), table_name="accounts")
    op.drop_table("accounts")
    op.execute("DROP FUNCTION journal_entries_guard()")
    op.execute("DROP FUNCTION journal_lines_guard()")
