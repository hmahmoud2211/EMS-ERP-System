"""Every tenant table, from every installed module, is keyed for organization isolation (D-054)."""

import pytest
from sqlalchemy import Index, UniqueConstraint

from app.core.modules import import_models
from app.modules import INSTALLED_MODULES
from app.shared.models.base import Base

# Like Alembic, load every module's models, so the tests see every table whichever tests run.
import_models(INSTALLED_MODULES)

# Tenant data carries `organization_id NOT NULL`. Roles, whose group-wide rows have none, are not.
TENANT_TABLES = sorted(
    name
    for name, table in Base.metadata.tables.items()
    if "organization_id" in table.columns and not table.columns["organization_id"].nullable
)


def test_the_installed_modules_tenant_tables_are_covered() -> None:
    expected = {"branches", "departments", "teams", "job_positions", "employees"}
    assert expected <= set(TENANT_TABLES)


@pytest.mark.parametrize("name", TENANT_TABLES)
def test_tenant_tables_are_indexed_by_organization(name: str) -> None:
    """Every query filters by organization first (ARCHITECTURE §8): an index must lead with it.

    A table without an `id` is keyed by its parents, such as an event's attendees. Nothing refers
    to its rows, so only the others need the key that composite foreign keys point to.
    """
    table = Base.metadata.tables[name]
    keys: list[Index | UniqueConstraint] = [*table.indexes]
    keys += [c for c in table.constraints if isinstance(c, UniqueConstraint)]
    leading = {next(iter(key.columns)).name for key in keys}
    assert "organization_id" in leading
    if "id" in table.columns:
        assert any(
            [column.name for column in key.columns] == ["organization_id", "id"] for key in keys
        ), "the target of composite foreign keys"
