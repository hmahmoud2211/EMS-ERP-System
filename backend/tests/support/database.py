"""Creates, migrates, and drops the throwaway test database (D-009: tests run on PostgreSQL).

The test database is `<dev database>_test` on the same server. It is dropped and recreated at the
start of every test session, migrated as the owner role, and used by the tests as the application
role, so missing grants fail the tests exactly as they would fail in production.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, MetaData, create_engine, pool, text
from sqlalchemy.engine import make_url

from app.core.config import Settings

BACKEND_DIR = Path(__file__).resolve().parents[2]
_DATABASE_NAME = re.compile(r"[a-z_][a-z0-9_]{0,62}")


@dataclass(frozen=True)
class DatabaseUrls:
    name: str
    app_url: str
    owner_url: str
    app_role: str


def derive_database(settings: Settings, suffix: str = "_test") -> DatabaseUrls:
    """URLs for a scratch database named after the configured one. Refuses unsafe targets."""
    owner = make_url(settings.database_migration_url.get_secret_value())
    app = make_url(settings.database_url.get_secret_value())
    name = f"{owner.database}{suffix}"
    if settings.is_production or not name.endswith(suffix) or not _DATABASE_NAME.fullmatch(name):
        msg = f"Refusing to use {name!r} as a scratch test database"
        raise RuntimeError(msg)
    return DatabaseUrls(
        name=name,
        app_url=app.set(database=name).render_as_string(hide_password=False),
        owner_url=owner.set(database=name).render_as_string(hide_password=False),
        app_role=settings.database_app_role,
    )


def _admin_engine(database: DatabaseUrls) -> Engine:
    url = make_url(database.owner_url).set(database="postgres")
    return create_engine(url, isolation_level="AUTOCOMMIT", poolclass=pool.NullPool)


def recreate_database(database: DatabaseUrls) -> None:
    engine = _admin_engine(database)
    with engine.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{database.name}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{database.name}"'))
    engine.dispose()


def drop_database(database: DatabaseUrls) -> None:
    engine = _admin_engine(database)
    with engine.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{database.name}" WITH (FORCE)'))
    engine.dispose()


def alembic_config(database: DatabaseUrls) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.attributes.update(
        database_url=database.owner_url, app_role=database.app_role, configure_logger=False
    )
    return config


def migrate(database: DatabaseUrls) -> None:
    command.upgrade(alembic_config(database), "head")


def create_tables(database: DatabaseUrls, metadata: MetaData) -> None:
    """Creates test-only tables as the owner, so the default privileges grant them to the app."""
    engine = create_engine(database.owner_url, poolclass=pool.NullPool)
    metadata.create_all(engine)
    engine.dispose()
