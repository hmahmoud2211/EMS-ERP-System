"""projects without a contract and progress from tasks

Revision ID: 60799572a8c6
Revises: 37a6806f7c42
Create Date: 2026-12-27 14:18:37.993401+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "60799572a8c6"
down_revision: str | Sequence[str] | None = "37a6806f7c42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# As they were when this migration was written: later changes come with migrations of their own.
_BEFORE = {
    "projects.create": (
        "Start projects from signed contracts",
        "بدء مشروعات من العقود الموقّعة",
    ),
    "projects.update": (
        "Change projects, their manager, progress, and documents, and start, hold, complete, "
        "close, or cancel them",
        "تعديل المشروعات ومديرها ونسبة إنجازها ومستنداتها، وبدؤها أو إيقافها مؤقتاً أو إتمامها "
        "أو إغلاقها أو إلغاؤها",
    ),
}
_AFTER = {
    "projects.create": (
        "Start projects, from signed contracts or without one",
        "بدء المشروعات، من العقود الموقّعة أو بدون عقد",
    ),
    "projects.update": (
        "Change projects, their manager, and documents, and start, hold, complete, close, or "
        "cancel them",
        "تعديل المشروعات ومديرها ومستنداتها، وبدؤها أو إيقافها مؤقتاً أو إتمامها أو إغلاقها "
        "أو إلغاؤها",
    ),
}


def _describe(texts: dict[str, tuple[str, str]]) -> None:
    for code, (english, arabic) in texts.items():
        op.execute(
            sa.text(
                "UPDATE permissions SET description_en = :english, description_ar = :arabic"
                " WHERE code = :code"
            ).bindparams(english=english, arabic=arabic, code=code)
        )


def upgrade() -> None:
    """A project may have no contract, and its progress is worked out from its tasks (D-138). What
    managers entered as progress goes: nothing reads it any more."""
    op.alter_column("projects", "contract_id", existing_type=sa.Uuid(), nullable=True)
    op.alter_column("projects", "customer_id", existing_type=sa.Uuid(), nullable=True)
    op.create_check_constraint(
        op.f("ck_projects_contract_has_customer"),
        "projects",
        "contract_id IS NULL OR customer_id IS NOT NULL",
    )
    op.drop_constraint(op.f("ck_projects_completed_is_whole"), "projects", type_="check")
    op.drop_constraint(op.f("ck_projects_completion_percent_range"), "projects", type_="check")
    op.drop_column("projects", "completion_percent")
    _describe(_AFTER)


def downgrade() -> None:
    """Refused by the database while there are projects without a contract."""
    _describe(_BEFORE)
    op.add_column(
        "projects",
        sa.Column("completion_percent", sa.SmallInteger(), server_default="0", nullable=False),
    )
    op.execute(
        "UPDATE projects SET completion_percent = 100 WHERE status IN ('completed', 'closed')"
    )
    op.create_check_constraint(
        op.f("ck_projects_completion_percent_range"),
        "projects",
        "completion_percent BETWEEN 0 AND 100",
    )
    op.create_check_constraint(
        op.f("ck_projects_completed_is_whole"),
        "projects",
        "status NOT IN ('completed', 'closed') OR completion_percent = 100",
    )
    op.drop_constraint(op.f("ck_projects_contract_has_customer"), "projects", type_="check")
    op.alter_column("projects", "customer_id", existing_type=sa.Uuid(), nullable=False)
    op.alter_column("projects", "contract_id", existing_type=sa.Uuid(), nullable=False)
