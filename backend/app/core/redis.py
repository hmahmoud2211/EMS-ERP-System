"""Redis client: cache, rate-limit counters (P1-09), Celery broker and pub/sub (Phase 2)."""

from redis.asyncio import Redis

from app.core.config import Settings


def create_redis(settings: Settings) -> Redis:
    return Redis.from_url(
        settings.redis_url.get_secret_value(),
        decode_responses=True,
        socket_connect_timeout=settings.readiness_timeout_seconds,
        health_check_interval=30,
    )


async def check_redis(client: Redis) -> None:
    """Readiness probe: raises if Redis is unreachable or refuses the credentials."""
    await client.ping()
