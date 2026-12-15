"""Queries of the completed keyed requests (DATABASE_SCHEMA §8). Repositories never commit."""

import uuid
from datetime import timedelta
from typing import Any, cast

from sqlalchemy import CursorResult, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from app.core.idempotency import Claim
from app.shared.models.idempotency import IdempotencyKey


async def find_active(
    session: AsyncSession, user_id: uuid.UUID, endpoint: str, key: uuid.UUID
) -> IdempotencyKey | None:
    statement = select(IdempotencyKey).where(
        IdempotencyKey.user_id == user_id,
        IdempotencyKey.endpoint == endpoint,
        IdempotencyKey.key == key,
        IdempotencyKey.expires_at > func.now(),
    )
    found: IdempotencyKey | None = await session.scalar(statement)
    return found


async def store(
    connection: AsyncConnection,
    key: uuid.UUID,
    claim: Claim,
    response: tuple[int, Any, dict[str, str]],
    lifetime: timedelta,
) -> None:
    """Stores a completed request. An expired row with the same scope, not yet deleted, is
    replaced; a live one cannot exist, because the request held the key's lock throughout."""
    status, body, headers = response
    statement = insert(IdempotencyKey).values(
        id=uuid.uuid7(),
        user_id=claim.user_id,
        endpoint=claim.endpoint,
        key=key,
        request_hash=claim.request_hash,
        response_status=status,
        response_body=body,
        response_headers=headers,
        expires_at=func.now() + lifetime,
    )
    replaced = {
        name: statement.excluded[name]
        for name in ("request_hash", "response_status", "response_body", "response_headers")
    }
    await connection.execute(
        statement.on_conflict_do_update(
            index_elements=["user_id", "endpoint", "key"],
            set_={
                **replaced,
                "created_at": func.now(),
                "expires_at": statement.excluded.expires_at,
            },
            where=IdempotencyKey.expires_at <= func.now(),
        )
    )


async def delete_expired(session: AsyncSession) -> int:
    statement = delete(IdempotencyKey).where(IdempotencyKey.expires_at <= func.now())
    # A DELETE returns a cursor result, which counts the rows.
    result = cast(CursorResult[Any], await session.execute(statement))
    return result.rowcount
