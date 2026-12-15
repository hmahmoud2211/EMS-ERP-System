"""Async database engine and the per-request session (Rule §23: one session per request).

Repositories never commit. Services own the transaction: they call `await session.commit()` once
their unit of work succeeds. A session that ends without a commit is rolled back when it closes.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings
from app.core.idempotency import idempotency_context
from app.shared.services import audit


def create_engine(
    settings: Settings, url: str | None = None, *, application_name: str = "ems-erp-api"
) -> AsyncEngine:
    # Every session the API or the worker opens records its changes in the audit log (D-073).
    audit.install()
    return create_async_engine(
        url or settings.database_url.get_secret_value(),
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=True,
        # Every session works in UTC; timestamps are converted for display on the client (Rule §18).
        connect_args={"options": "-c timezone=UTC", "application_name": application_name},
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request, closed (and rolled back if uncommitted).

    A request with an `Idempotency-Key` runs in the transaction its middleware opened (D-087): the
    session joins it, and a service's commit releases a savepoint. The middleware commits.
    """
    context = idempotency_context(request)
    if context is not None:
        async with AsyncSession(
            bind=context.connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
            autoflush=False,
        ) as session:
            yield session
        return
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.resources.session_factory
    async with session_factory() as session:
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db_session)]


async def check_database(engine: AsyncEngine) -> None:
    """Readiness probe: raises if PostgreSQL is unreachable."""
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
