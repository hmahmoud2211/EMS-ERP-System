"""The idempotency-key service: the request hash, the key's lock, storing and expiry (D-087)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.idempotency import Claim
from app.shared.models.idempotency import IdempotencyKey
from app.shared.repositories import idempotency as repository
from app.shared.services.idempotency import delete_expired, request_hash, try_lock

REQUEST = ("POST", "/api/v1/widgets", "b=2&a=1", "0193a1b2-0000-7000-8000-000000000001", b"{}")


def test_the_same_request_has_the_same_hash() -> None:
    assert request_hash(*REQUEST) == request_hash(*REQUEST)
    assert len(request_hash(*REQUEST)) == 32


def test_the_query_order_does_not_matter() -> None:
    method, path, _, organization, body = REQUEST
    assert request_hash(method, path, "a=1&b=2", organization, body) == request_hash(*REQUEST)


@pytest.mark.parametrize(
    "changed",
    [
        ("PUT", *REQUEST[1:]),
        (REQUEST[0], "/api/v1/widgets/2", *REQUEST[2:]),
        (*REQUEST[:2], "a=1", *REQUEST[3:]),
        (*REQUEST[:3], None, REQUEST[4]),
        (*REQUEST[:4], b'{"a": 1}'),
        # The parts are length-prefixed, so moving text from one to the next changes the hash.
        ("POS", "T/api/v1/widgets", *REQUEST[2:]),
    ],
)
def test_every_part_of_the_request_counts(changed: tuple[str, str, str, str | None, bytes]) -> None:
    assert request_hash(*changed) != request_hash(*REQUEST)


async def test_a_key_is_held_by_one_transaction_at_a_time(db_engine: AsyncEngine) -> None:
    key = uuid.uuid4()
    async with db_engine.connect() as first, db_engine.connect() as second:
        async with first.begin():
            assert await try_lock(first, key)
            async with second.begin():
                assert not await try_lock(second, key)
                assert await try_lock(second, uuid.uuid4())
        # The first transaction ended, so the lock went with it.
        async with second.begin():
            assert await try_lock(second, key)


def _claim(endpoint: str = "POST /api/v1/widgets") -> Claim:
    return Claim(uuid.uuid7(), endpoint, request_hash(*REQUEST))


async def _rows(session: AsyncSession, claim: Claim) -> list[IdempotencyKey]:
    statement = select(IdempotencyKey).where(IdempotencyKey.user_id == claim.user_id)
    return list(await session.scalars(statement.execution_options(populate_existing=True)))


async def test_a_live_row_is_never_replaced(db_session: AsyncSession) -> None:
    claim, key = _claim(), uuid.uuid4()
    connection = await db_session.connection()
    await repository.store(connection, key, claim, (201, {"n": 1}, {}), timedelta(hours=24))
    await repository.store(connection, key, claim, (200, {"n": 2}, {}), timedelta(hours=24))

    [row] = await _rows(db_session, claim)
    assert (row.response_status, row.response_body) == (201, {"n": 1})
    found = await repository.find_active(db_session, claim.user_id, claim.endpoint, key)
    assert found is not None
    assert found.id == row.id


async def test_an_expired_row_is_neither_found_nor_kept(db_session: AsyncSession) -> None:
    expired, live = _claim(), _claim()
    long_ago = datetime.now(UTC) - timedelta(days=2)
    key = uuid.uuid4()
    db_session.add(
        IdempotencyKey(
            user_id=expired.user_id,
            endpoint=expired.endpoint,
            key=key,
            request_hash=expired.request_hash,
            response_status=200,
            response_body=None,
            created_at=long_ago,
            expires_at=long_ago + timedelta(hours=24),
        )
    )
    connection = await db_session.connection()
    await repository.store(connection, uuid.uuid4(), live, (200, None, {}), timedelta(hours=24))
    await db_session.flush()

    assert await repository.find_active(db_session, expired.user_id, expired.endpoint, key) is None
    assert await delete_expired(db_session) >= 1
    assert await _rows(db_session, expired) == []
    assert len(await _rows(db_session, live)) == 1
