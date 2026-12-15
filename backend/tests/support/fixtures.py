"""Shared fixtures: settings, the PostgreSQL test database, and transactional sessions.

Tests that request `settings`, `db_engine`, or `db_session` need the Docker Compose PostgreSQL
(`docker compose up -d`), and `storage` its MinIO. Pure unit tests need nothing.
"""

import uuid
from collections.abc import AsyncIterator, Iterator

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.config import Environment, Settings, get_settings
from app.core.database import create_engine
from app.integrations.object_storage import ObjectStorage
from tests.support.database import (
    DatabaseUrls,
    create_tables,
    derive_database,
    drop_database,
    migrate,
    recreate_database,
)
from tests.support.factories import QueryItemFactory
from tests.support.files import temporary_bucket
from tests.support.models import FixtureBase


@pytest.fixture(scope="session")
def test_database() -> Iterator[DatabaseUrls]:
    """A fresh, migrated database for the whole session, dropped at the end."""
    database = derive_database(get_settings())
    recreate_database(database)
    migrate(database)
    create_tables(database, FixtureBase.metadata)
    yield database
    drop_database(database)


# Synthetic, test-only signing keys (never used outside tests).
TEST_JWT_KEYS = "test-current:" + "c" * 48 + ",test-previous:" + "p" * 48


@pytest.fixture(scope="session")
def settings(test_database: DatabaseUrls) -> Settings:
    """Settings pointing at the test database, in the test environment.

    Password hashing uses the OWASP minimum cost, so tests that sign in stay fast.
    """
    return get_settings().model_copy(
        update={
            "app_environment": Environment.TEST,
            "database_url": SecretStr(test_database.app_url),
            "database_migration_url": SecretStr(test_database.owner_url),
            "auth_jwt_keys": SecretStr(TEST_JWT_KEYS),
            "password_hash_time_cost": 2,
            "password_hash_memory_kib": 19456,
            "password_hash_parallelism": 1,
            # Fresh rate-limit counters for every run: synthetic identifiers repeat across runs.
            "rate_limit_namespace": f"test-{uuid.uuid7().hex[-12:]}",
            "storage_bucket": f"ems-erp-test-{uuid.uuid7().hex[-12:]}",
        }
    )


@pytest.fixture(scope="session")
async def storage(settings: Settings) -> AsyncIterator[ObjectStorage]:
    """The run's own bucket in the Docker Compose MinIO, removed at the end."""
    async with temporary_bucket(ObjectStorage(settings)) as bucket:
        yield bucket


@pytest.fixture(scope="session")
async def db_engine(settings: Settings) -> AsyncIterator[AsyncEngine]:
    """Connects as the application role, like the running API."""
    engine = create_engine(settings)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """A session inside a transaction that is always rolled back.

    Service code may call `commit()`: with `create_savepoint`, that releases a savepoint instead of
    committing, so no test can leak data into another.
    """
    async with db_engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
            autoflush=False,
        )
        try:
            yield session
        finally:
            await session.close()
            if transaction.is_active:
                await transaction.rollback()


@pytest.fixture
def query_items() -> QueryItemFactory:
    return QueryItemFactory()
