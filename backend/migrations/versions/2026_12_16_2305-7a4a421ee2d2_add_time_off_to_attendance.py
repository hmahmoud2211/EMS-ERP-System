"""Add time off to attendance: the days another module's record, such as approved leave, excuses an
employee from (P3-08, D-107). A recorded day keeps what it was excused from, and one that nobody came
to because of it is `on_leave`.

Revision ID: 7a4a421ee2d2
Revises: 19f89c6181e0
Create Date: 2026-12-16 23:05:39.812764+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "7a4a421ee2d2"
down_revision: str | Sequence[str] | None = "19f89c6181e0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_STATUS = "ck_attendance_records_status"
_TIME_OFF = "ck_attendance_records_time_off"
_BEFORE = "status IN ('open', 'present', 'incomplete', 'absent', 'off')"
_AFTER = "status IN ('open', 'present', 'incomplete', 'absent', 'on_leave', 'off')"


def upgrade() -> None:
    op.create_table(
        "attendance_time_off",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("part", sa.String(length=20), nullable=False),
        sa.Column("source_type", sa.String(length=80), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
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
            "part IN ('full', 'morning', 'afternoon')", name=op.f("ck_attendance_time_off_part")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_attendance_time_off_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_attendance_time_off_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance_time_off")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_attendance_time_off_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "employee_id",
            "work_date",
            "part",
            name=op.f("uq_attendance_time_off_organization_id_employee_id_work_date_part"),
        ),
    )
    op.create_index(
        op.f("ix_attendance_time_off_organization_id_source_type_source_id"),
        "attendance_time_off",
        ["organization_id", "source_type", "source_id"],
        unique=False,
    )
    op.add_column("attendance_records", sa.Column("time_off", sa.String(length=20), nullable=True))
    op.create_check_constraint(
        op.f(_TIME_OFF), "attendance_records", "time_off IN ('full', 'morning', 'afternoon')"
    )
    op.drop_constraint(op.f(_STATUS), "attendance_records", type_="check")
    op.create_check_constraint(op.f(_STATUS), "attendance_records", _AFTER)


def downgrade() -> None:
    # What they had worked out to without it: nothing to work, and nothing worked.
    op.execute("UPDATE attendance_records SET status = 'off' WHERE status = 'on_leave'")
    op.drop_constraint(op.f(_STATUS), "attendance_records", type_="check")
    op.create_check_constraint(op.f(_STATUS), "attendance_records", _BEFORE)
    op.drop_constraint(op.f(_TIME_OFF), "attendance_records", type_="check")
    op.drop_column("attendance_records", "time_off")
    op.drop_index(
        op.f("ix_attendance_time_off_organization_id_source_type_source_id"),
        table_name="attendance_time_off",
    )
    op.drop_table("attendance_time_off")
