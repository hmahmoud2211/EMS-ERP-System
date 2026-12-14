"""Redis sliding-window rate limits (API_CONVENTIONS §18, SECURITY §3.9).

Each hit is a member of a sorted set scored by Redis server time, so every API process shares one
clock. A Lua script drops the hits older than the window, counts the rest, and records the new hit
only if it fits, in one atomic step.

Subjects are hashed into the key, so identifiers and IP addresses never appear in Redis. If Redis is
unreachable, limited routes answer `503 service_unavailable` rather than run without a limit.
"""

import hashlib
import math
import uuid
from dataclasses import dataclass
from typing import Annotated, Final

from fastapi import Depends
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.exceptions import AppError, ErrorCode
from app.core.resources import Resources

KEY_PREFIX: Final = "ems:rate"

# KEYS[1]: the window key. ARGV: window in ms, limit, a unique member for this hit.
# Returns {allowed (0 or 1), hits in the window, ms until the oldest hit leaves the window}.
_SLIDING_WINDOW: Final = """
local now_parts = redis.call('TIME')
local now = tonumber(now_parts[1]) * 1000 + math.floor(tonumber(now_parts[2]) / 1000)
local window = tonumber(ARGV[1])
local limit = tonumber(ARGV[2])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - window)
local count = redis.call('ZCARD', KEYS[1])
local allowed = 0
if count < limit then
  redis.call('ZADD', KEYS[1], now, ARGV[3])
  redis.call('PEXPIRE', KEYS[1], window)
  count = count + 1
  allowed = 1
end
local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
local reset = window
if oldest[2] then reset = tonumber(oldest[2]) + window - now end
return {allowed, count, reset}
"""


@dataclass(frozen=True)
class RateLimit:
    """A limit class, such as `auth_login.identifier`: `limit` hits per `window_seconds`."""

    name: str
    limit: int
    window_seconds: int


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    reset_seconds: int

    @property
    def headers(self) -> dict[str, str]:
        """`RateLimit-*` response headers, plus `Retry-After` when the hit was refused."""
        headers = {
            "RateLimit-Limit": str(self.limit),
            "RateLimit-Remaining": str(self.remaining),
            "RateLimit-Reset": str(self.reset_seconds),
        }
        if not self.allowed:
            headers["Retry-After"] = str(self.reset_seconds)
        return headers


def subject(*parts: object) -> str:
    """A stable, non-reversible subject for a key, such as a normalized identifier or an IP."""
    joined = "\x1f".join(str(part) for part in parts)
    return hashlib.sha256(joined.encode()).hexdigest()


class RateLimiter:
    def __init__(self, redis: Redis, *, enabled: bool = True, namespace: str = "") -> None:
        self.redis = redis
        self.enabled = enabled
        # Separates deployments, or test runs, that share one Redis.
        self.prefix = f"{KEY_PREFIX}:{namespace}" if namespace else KEY_PREFIX

    async def hit(self, limit: RateLimit, subject_key: str) -> RateLimitResult:
        """Counts one hit for the subject, if it fits in the window."""
        if not self.enabled:
            return RateLimitResult(True, limit.limit, limit.limit, limit.window_seconds)
        key = f"{self.prefix}:{limit.name}:{subject_key}"
        window_ms = limit.window_seconds * 1000
        try:
            raw = await self.redis.eval(
                _SLIDING_WINDOW, 1, key, window_ms, limit.limit, str(uuid.uuid7())
            )
        except RedisError as error:
            raise AppError(ErrorCode.SERVICE_UNAVAILABLE) from error
        allowed, count, reset_ms = (int(value) for value in raw)
        return RateLimitResult(
            allowed=bool(allowed),
            limit=limit.limit,
            remaining=max(limit.limit - count, 0),
            reset_seconds=max(math.ceil(reset_ms / 1000), 1),
        )

    async def enforce(self, limit: RateLimit, subject_key: str) -> RateLimitResult:
        """Counts the hit, or raises `429 rate_limited` with `Retry-After` when it doesn't fit."""
        result = await self.hit(limit, subject_key)
        if not result.allowed:
            raise AppError(ErrorCode.RATE_LIMITED, headers=result.headers)
        return result


def _request_limiter(resources: Resources) -> RateLimiter:
    settings = resources.settings
    return RateLimiter(
        resources.redis,
        enabled=settings.rate_limits_enabled,
        namespace=settings.rate_limit_namespace,
    )


# FastAPI dependency: the rate limiter of the running app.
Limiter = Annotated[RateLimiter, Depends(_request_limiter)]
