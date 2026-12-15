"""Add every currency that is legal tender, and who may switch them on (P2-09, D-095).

The new ones start off. The codes, names, and minor units come from migrations/data/currencies.json
(`scripts/generate_reference_data.py`). Seeds `settings.currencies.manage`, for `super_admin` only:
the list is every organization's.

Revision ID: e4a1b7c05d32
Revises: c68a9bf2736c
Create Date: 2026-12-15 20:30:00.000000+00:00
"""

import json
import uuid
from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision: str = "e4a1b7c05d32"
down_revision: str | Sequence[str] | None = "c68a9bf2736c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_DATA = Path(__file__).resolve().parents[1] / "data" / "currencies.json"
# The ones the system started with, which revision 3d226268a17e owns.
_FIRST = ("EGP", "SAR", "OMR", "USD", "EUR")
_PERMISSION = {
    "code": "settings.currencies.manage",
    "english": "Choose the currencies every organization can use",
    "arabic": "اختيار العملات التي يمكن لكل الجهات استخدامها",
}


def upgrade() -> None:
    bind = op.get_bind()
    currencies = json.loads(_DATA.read_text("utf-8"))["currencies"]
    insert = sa.text(
        "INSERT INTO currencies (code, name_en, name_ar, symbol, minor_units, is_active)"
        " VALUES (:code, :name_en, :name_ar, :symbol, :minor_units, false)"
    )
    bind.execute(insert, [each for each in currencies if each["code"] not in _FIRST])

    permission_id = uuid.uuid7()
    bind.execute(
        sa.text(
            "INSERT INTO permissions (id, code, module_id, resource, action, description_en,"
            " description_ar, is_sensitive, scope_applicable) VALUES (:id, :code, 'settings',"
            " 'currencies', 'manage', :english, :arabic, false, true)"
        ),
        {"id": permission_id, **_PERMISSION},
    )
    bind.execute(
        sa.text(
            "INSERT INTO role_permissions (role_id, permission_id, data_scope) SELECT id, :id,"
            " 'all' FROM roles WHERE organization_id IS NULL AND code = 'super_admin'"
        ),
        {"id": permission_id},
    )


def downgrade() -> None:
    """Fails while an organization uses one of the currencies, rather than lose it."""
    bind = op.get_bind()
    named = {"code": _PERMISSION["code"]}
    bind.execute(
        sa.text(
            "DELETE FROM role_permissions WHERE permission_id IN"
            " (SELECT id FROM permissions WHERE code = :code)"
        ),
        named,
    )
    bind.execute(sa.text("DELETE FROM permissions WHERE code = :code"), named)
    first: sa.BindParameter[Sequence[str]] = sa.bindparam("first", expanding=True)
    bind.execute(
        sa.text("DELETE FROM currencies WHERE code NOT IN :first").bindparams(first),
        {"first": _FIRST},
    )
