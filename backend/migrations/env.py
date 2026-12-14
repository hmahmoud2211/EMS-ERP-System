"""Alembic environment.

Migrations run as the owner role (DATABASE_MIGRATION_URL) over a synchronous psycopg connection.
The application role, the user in DATABASE_URL, receives table privileges from the first revision
(D-045). Tests pass `database_url` and `app_role` through `config.attributes` instead.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings
from app.core.modules import import_models
from app.modules import INSTALLED_MODULES
from app.shared.models.base import Base

config = context.config

if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name, disable_existing_loggers=False)

import_models(INSTALLED_MODULES)
target_metadata = Base.metadata

if "app_role" not in config.attributes:
    config.attributes["app_role"] = get_settings().database_app_role


def _database_url() -> str:
    url: str | None = config.attributes.get("database_url")
    return url or get_settings().database_migration_url.get_secret_value()


def run_migrations_offline() -> None:
    """Writes the SQL script instead of connecting (alembic upgrade head --sql)."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(
        _database_url(),
        poolclass=pool.NullPool,
        connect_args={"options": "-c timezone=UTC", "application_name": "ems-erp-migrations"},
    )
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata, compare_type=True
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
