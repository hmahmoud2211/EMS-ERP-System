"""add the product catalogue

Revision ID: ec14c0e93b43
Revises: 2aef96ce20f3
Create Date: 2026-12-24 07:47:31.213858+00:00
"""

import uuid
from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op


revision: str = "ec14c0e93b43"
down_revision: str | Sequence[str] | None = "2aef96ce20f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "inventory.view": ("View products and what is in stock", "عرض المنتجات والمخزون"),
    "inventory.products.manage": (
        "Set up products, categories, manufacturers, and units",
        "إعداد المنتجات والفئات والشركات المصنّعة ووحدات القياس",
    ),
}
_VIEW = ("inventory.view",)
_MANAGE = ("inventory.products.manage",)
# As in the role matrix (PERMISSIONS §6.4). The catalogue is the whole organization's, so whoever
# looks after a branch's warehouse keeps it with an organization-wide grant (D-161). The project
# roles get theirs with the `project` scope (P6-15).
_GRANTS = (
    ("super_admin", "all", _VIEW + _MANAGE),
    ("ceo", "all", _VIEW),
    ("auditor", "all", _VIEW),
    ("general_manager", "organization", _VIEW),
    ("department_manager", "department", _VIEW),
    ("finance_manager", "organization", _VIEW),
    ("accountant", "organization", _VIEW),
    ("sales_manager", "organization", _VIEW),
    ("sales_engineer", "organization", _VIEW),
    ("procurement_manager", "organization", _VIEW),
    ("purchasing_officer", "organization", _VIEW),
    ("warehouse_manager", "branch", _VIEW),
    ("warehouse_manager", "organization", _MANAGE),
    ("warehouse_keeper", "branch", _VIEW),
    ("maintenance_engineer", "own", _VIEW),
)
# What an organization's catalogue starts with (requirements §15).
_UNITS = (
    ("PCS", "Piece", "قطعة", 0),
    ("SET", "Set", "طقم", 0),
    ("BOX", "Box", "صندوق", 0),
    ("ROLL", "Roll", "لفة", 0),
    ("M", "Metre", "متر", 2),
    ("M2", "Square metre", "متر مربع", 2),
    ("KG", "Kilogram", "كيلوجرام", 3),
    ("L", "Litre", "لتر", 3),
    ("HOUR", "Hour", "ساعة", 2),
    ("DAY", "Day", "يوم", 2),
)
_CATEGORIES = (
    ("PLC", "PLCs", "وحدات التحكم المنطقية المبرمجة"),
    ("SENSOR", "Sensors", "الحساسات"),
    ("FLOW", "Flow meters", "أجهزة قياس التدفق"),
    ("PRESSURE", "Pressure transmitters", "أجهزة إرسال الضغط"),
    ("PANEL", "Control panels", "لوحات التحكم"),
    ("VFD", "Variable frequency drives", "مغيرات التردد"),
    ("SERVER", "Servers", "الخوادم"),
    ("SWITCH", "Network switches", "محولات الشبكة"),
    ("ROUTER", "Routers", "أجهزة التوجيه"),
    ("ELECTRICAL", "Electrical components", "المكونات الكهربائية"),
    ("GATEWAY", "Industrial gateways", "البوابات الصناعية"),
    ("SPARE", "Spare parts", "قطع الغيار"),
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


def _list_table(name: str, column: sa.ColumnClause[Any]) -> sa.TableClause:
    return sa.table(
        name,
        sa.column("id", sa.Uuid),
        sa.column("organization_id", sa.Uuid),
        sa.column("code", sa.String),
        sa.column("name_en", sa.String),
        sa.column("name_ar", sa.String),
        column,
    )


_units = _list_table("units_of_measure", sa.column("decimal_places", sa.SmallInteger))
_categories = _list_table("product_categories", sa.column("path", sa.Text))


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


def _set_up_catalogues() -> None:
    """Of the organizations there are. A new one gets its own when it is created."""
    for organization_id in op.get_bind().execute(sa.text("SELECT id FROM organizations")).scalars():
        units = [
            {
                "id": uuid.uuid7(),
                "organization_id": organization_id,
                "code": code,
                "name_en": english,
                "name_ar": arabic,
                "decimal_places": decimal_places,
            }
            for code, english, arabic, decimal_places in _UNITS
        ]
        op.bulk_insert(_units, units)
        categories = []
        for code, english, arabic in _CATEGORIES:
            category_id = uuid.uuid7()
            categories.append(
                {
                    "id": category_id,
                    "organization_id": organization_id,
                    "code": code,
                    "name_en": english,
                    "name_ar": arabic,
                    "path": f"/{category_id}/",
                }
            )
        op.bulk_insert(_categories, categories)


def upgrade() -> None:
    op.create_table(
        "manufacturers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("country_code", sa.CHAR(length=2), nullable=True),
        sa.Column("website", sa.String(length=200), nullable=True),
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
            "status IN ('active', 'inactive')", name=op.f("ck_manufacturers_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_manufacturers_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["country_code"],
            ["countries.code"],
            name=op.f("fk_manufacturers_country_code_countries"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_manufacturers_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_manufacturers_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_manufacturers_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_manufacturers")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_manufacturers_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_manufacturers_organization_id_id")
        ),
    )
    op.create_table(
        "product_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("path", sa.Text(), nullable=False),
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
            "status IN ('active', 'inactive')", name=op.f("ck_product_categories_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_product_categories_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_product_categories_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "parent_id"],
            ["product_categories.organization_id", "product_categories.id"],
            name="fk_product_categories_parent",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_product_categories_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_product_categories_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product_categories")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_product_categories_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_product_categories_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_product_categories_organization_id_parent_id"),
        "product_categories",
        ["organization_id", "parent_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_product_categories_path"),
        "product_categories",
        ["path"],
        unique=False,
        postgresql_ops={"path": "text_pattern_ops"},
    )
    op.create_table(
        "units_of_measure",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("decimal_places", sa.SmallInteger(), nullable=False),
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
            "status IN ('active', 'inactive')", name=op.f("ck_units_of_measure_status")
        ),
        sa.CheckConstraint(
            "decimal_places BETWEEN 0 AND 4", name=op.f("ck_units_of_measure_decimal_places_range")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_units_of_measure_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_units_of_measure_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_units_of_measure_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_units_of_measure_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_units_of_measure")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_units_of_measure_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_units_of_measure_organization_id_id")
        ),
    )
    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("unit_id", sa.Uuid(), nullable=False),
        sa.Column("manufacturer_id", sa.Uuid(), nullable=True),
        sa.Column("brand", sa.String(length=100), nullable=True),
        sa.Column("model_number", sa.String(length=100), nullable=True),
        sa.Column("part_number", sa.String(length=100), nullable=True),
        sa.Column("barcode", sa.String(length=200), nullable=True),
        sa.Column("tracking", sa.String(length=10), server_default="none", nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(name_en, '') || ' ' || coalesce(name_ar, '') || ' ' || coalesce(brand, '') || ' ' || coalesce(model_number, '') || ' ' || coalesce(part_number, '') || ' ' || coalesce(barcode, ''))",
                persisted=True,
            ),
            nullable=False,
        ),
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
            "kind <> 'service' OR tracking = 'none'",
            name=op.f("ck_products_service_is_not_tracked"),
        ),
        sa.CheckConstraint(
            "kind IN ('equipment', 'spare_part', 'consumable', 'service')",
            name=op.f("ck_products_kind"),
        ),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_products_status")),
        sa.CheckConstraint(
            "tracking IN ('none', 'lot', 'serial')", name=op.f("ck_products_tracking")
        ),
        sa.CheckConstraint(
            "char_length(description) <= 4000", name=op.f("ck_products_description_length")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_products_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_products_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "category_id"],
            ["product_categories.organization_id", "product_categories.id"],
            name=op.f("fk_products_organization_id_category_id_product_categories"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "manufacturer_id"],
            ["manufacturers.organization_id", "manufacturers.id"],
            name=op.f("fk_products_organization_id_manufacturer_id_manufacturers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "unit_id"],
            ["units_of_measure.organization_id", "units_of_measure.id"],
            name=op.f("fk_products_organization_id_unit_id_units_of_measure"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_products_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_products_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_products")),
        sa.UniqueConstraint(
            "organization_id", "barcode", name=op.f("uq_products_organization_id_barcode")
        ),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_products_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id",
            "manufacturer_id",
            "part_number",
            name=op.f("uq_products_organization_id_manufacturer_id_part_number"),
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_products_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_products_organization_id_category_id"),
        "products",
        ["organization_id", "category_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_products_organization_id_unit_id"),
        "products",
        ["organization_id", "unit_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_products_search_text"),
        "products",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "product_specifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("label_en", sa.String(length=100), nullable=True),
        sa.Column("label_ar", sa.String(length=100), nullable=True),
        sa.Column("text_value", sa.String(length=300), nullable=True),
        sa.Column("number_value", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("yes_no_value", sa.Boolean(), nullable=True),
        sa.Column("number_unit", sa.String(length=20), nullable=True),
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
            "label_en IS NOT NULL OR label_ar IS NOT NULL",
            name=op.f("ck_product_specifications_label_present"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(text_value, number_value, yes_no_value) = 1",
            name=op.f("ck_product_specifications_one_value"),
        ),
        sa.CheckConstraint(
            "number_unit IS NULL OR number_value IS NOT NULL",
            name=op.f("ck_product_specifications_unit_of_number"),
        ),
        sa.CheckConstraint(
            "position > 0", name=op.f("ck_product_specifications_position_positive")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_product_specifications_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name=op.f("fk_product_specifications_organization_id_product_id_products"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_product_specifications_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_product_specifications_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product_specifications")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_product_specifications_organization_id_id")
        ),
        sa.UniqueConstraint(
            "product_id", "position", name=op.f("uq_product_specifications_product_id_position")
        ),
    )
    _seed()
    _set_up_catalogues()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_table("product_specifications")
    op.drop_index(
        op.f("ix_products_search_text"),
        table_name="products",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_products_organization_id_unit_id"), table_name="products")
    op.drop_index(op.f("ix_products_organization_id_category_id"), table_name="products")
    op.drop_table("products")
    op.drop_table("units_of_measure")
    op.drop_index(
        op.f("ix_product_categories_path"),
        table_name="product_categories",
        postgresql_ops={"path": "text_pattern_ops"},
    )
    op.drop_index(
        op.f("ix_product_categories_organization_id_parent_id"), table_name="product_categories"
    )
    op.drop_table("product_categories")
    op.drop_table("manufacturers")
