"""Fixtures for the audit kernel: synthetic audited records and an owner-role session.

The owner session is for tampering tests only: it can switch off the append-only trigger inside
its own transaction, which is always rolled back.
"""

import uuid
from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import pool, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.shared.models.audit import AuditEvent
from app.shared.services import audit
from tests.support.database import DatabaseUrls
from tests.support.models import AuditedItem


def new_item(organization_id: uuid.UUID | None, **overrides: Any) -> AuditedItem:
    values: dict[str, Any] = {
        "id": uuid.uuid7(),
        "organization_id": organization_id,
        "name": "Synthetic item",
        "amount": Decimal("10.5000"),
        "note": "Synthetic note",
        "token_hash": "ab" * 32,
        "views": 3,
    }
    return AuditedItem(**(values | overrides))


async def chain_events(session: AsyncSession, chain_id: uuid.UUID) -> list[AuditEvent]:
    statement = (
        select(AuditEvent)
        .where(AuditEvent.chain_id == chain_id)
        .order_by(AuditEvent.chain_seq)
        .execution_options(populate_existing=True)
    )
    return list((await session.execute(statement)).scalars())


@pytest.fixture
def organization_id() -> uuid.UUID:
    """A fresh chain for each test."""
    return uuid.uuid7()


@pytest.fixture
async def owner_session(test_database: DatabaseUrls) -> AsyncIterator[AsyncSession]:
    """A session as the owner role, in a transaction that is always rolled back."""
    audit.install()
    engine = create_async_engine(test_database.owner_url, poolclass=pool.NullPool)
    async with engine.connect() as connection:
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
            await transaction.rollback()
    await engine.dispose()
