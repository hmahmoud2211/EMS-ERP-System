"""The Redis sliding-window rate limiter (API_CONVENTIONS §18)."""

import uuid
from collections.abc import AsyncIterator

import pytest
from redis.asyncio import Redis

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.redis import create_redis
from app.shared.services.rate_limit import KEY_PREFIX, RateLimit, RateLimiter, subject


@pytest.fixture
async def redis(settings: Settings) -> AsyncIterator[Redis]:
    client = create_redis(settings)
    yield client
    await client.aclose()


def _limit(limit: int = 3) -> RateLimit:
    return RateLimit(f"test.{uuid.uuid7().hex}", limit=limit, window_seconds=60)


async def test_counts_hits_and_refuses_past_the_limit(redis: Redis) -> None:
    limiter, limit, key = RateLimiter(redis), _limit(), subject("synthetic")
    results = [await limiter.hit(limit, key) for _ in range(4)]
    assert [(r.allowed, r.remaining) for r in results] == [
        (True, 2),
        (True, 1),
        (True, 0),
        (False, 0),
    ]
    assert results[-1].headers["Retry-After"] == results[-1].headers["RateLimit-Reset"]
    assert 0 < results[-1].reset_seconds <= 60
    with pytest.raises(AppError) as raised:
        await limiter.enforce(limit, key)
    assert (raised.value.code, raised.value.status_code) == ("rate_limited", 429)
    assert raised.value.headers["RateLimit-Limit"] == "3"


async def test_subjects_are_counted_apart_and_hashed(redis: Redis) -> None:
    limiter, limit = RateLimiter(redis), _limit(limit=1)
    assert (await limiter.hit(limit, subject("someone@example.test"))).allowed
    assert (await limiter.hit(limit, subject("other@example.test"))).allowed
    keys = [key async for key in redis.scan_iter(f"{KEY_PREFIX}:{limit.name}:*")]
    assert len(keys) == 2
    assert all("example" not in key for key in keys)


async def test_namespaces_keep_counts_apart(redis: Redis) -> None:
    limit, key, run = _limit(limit=1), subject("synthetic"), uuid.uuid7().hex[-8:]
    first = RateLimiter(redis, namespace=f"a-{run}")
    second = RateLimiter(redis, namespace=f"b-{run}")
    assert (await first.hit(limit, key)).allowed
    assert (await second.hit(limit, key)).allowed
    assert not (await first.hit(limit, key)).allowed
    keys = {k async for k in redis.scan_iter(f"{KEY_PREFIX}:*-{run}:{limit.name}:*")}
    assert keys == {f"{KEY_PREFIX}:{ns}-{run}:{limit.name}:{key}" for ns in ("a", "b")}


async def test_a_disabled_limiter_allows_everything(redis: Redis) -> None:
    limiter, limit = RateLimiter(redis, enabled=False), _limit(limit=1)
    assert all([(await limiter.hit(limit, "s")).allowed for _ in range(3)])


async def test_an_unreachable_redis_refuses_instead_of_allowing(settings: Settings) -> None:
    unreachable = Redis(host="127.0.0.1", port=1, socket_connect_timeout=0.2)
    with pytest.raises(AppError) as raised:
        await RateLimiter(unreachable).hit(_limit(), "s")
    assert (raised.value.code, raised.value.status_code) == ("service_unavailable", 503)
    await unreachable.aclose()
