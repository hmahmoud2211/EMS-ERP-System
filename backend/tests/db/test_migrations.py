"""Migration consistency (Rule §13): one head, a clean upgrade from empty, no drift, and a clean
downgrade. Runs on its own scratch database so the shared test database is untouched.
"""

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, pool, text

from app.core.config import get_settings
from tests.support.database import (
    DatabaseUrls,
    alembic_config,
    derive_database,
    drop_database,
    recreate_database,
)


@pytest.fixture(scope="module")
def scratch_database() -> Iterator[DatabaseUrls]:
    database = derive_database(get_settings(), suffix="_migrations_test")
    recreate_database(database)
    yield database
    drop_database(database)


def test_there_is_exactly_one_head(scratch_database: DatabaseUrls) -> None:
    script = ScriptDirectory.from_config(alembic_config(scratch_database))
    assert len(script.get_heads()) == 1


def test_upgrade_check_downgrade_upgrade(scratch_database: DatabaseUrls) -> None:
    config = alembic_config(scratch_database)
    command.upgrade(config, "head")
    command.check(config)  # Raises if the models and the migrations disagree.
    command.downgrade(config, "base")
    command.upgrade(config, "head")

    engine = create_engine(scratch_database.owner_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        heads = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    engine.dispose()
    assert heads == ScriptDirectory.from_config(config).get_heads()
