"""Password hashing with Argon2id (SECURITY §3.1).

Hashing and verification are CPU-bound, so they run in a worker thread and never block the event
loop. Unknown accounts are checked against a dummy hash, so a failed sign-in takes the same time
whether or not the account exists.
"""

import asyncio
import secrets
from functools import cache, cached_property

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings


class Passwords:
    def __init__(self, time_cost: int, memory_kib: int, parallelism: int) -> None:
        self._hasher = PasswordHasher(
            time_cost=time_cost, memory_cost=memory_kib, parallelism=parallelism
        )

    @cached_property
    def _dummy_hash(self) -> str:
        return self._hasher.hash(secrets.token_urlsafe(32))

    async def hash(self, password: str) -> str:
        return await asyncio.to_thread(self._hasher.hash, password)

    async def verify(self, password_hash: str | None, password: str) -> bool:
        """Whether `password` matches. A missing hash is checked against the dummy, and fails."""
        target = password_hash if password_hash is not None else self._dummy_hash
        matched = await asyncio.to_thread(self._matches, target, password)
        return matched and password_hash is not None

    async def matches_any(self, password_hashes: list[str], password: str) -> bool:
        for password_hash in password_hashes:
            if await asyncio.to_thread(self._matches, password_hash, password):
                return True
        return False

    def needs_rehash(self, password_hash: str) -> bool:
        """Whether the hash used other parameters, so the next sign-in replaces it."""
        return self._hasher.check_needs_rehash(password_hash)

    def _matches(self, password_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except VerificationError, InvalidHashError:
            return False


@cache
def _passwords(time_cost: int, memory_kib: int, parallelism: int) -> Passwords:
    return Passwords(time_cost, memory_kib, parallelism)


def passwords_for(settings: Settings) -> Passwords:
    """One hasher per parameter set, so its dummy hash is computed once."""
    return _passwords(
        settings.password_hash_time_cost,
        settings.password_hash_memory_kib,
        settings.password_hash_parallelism,
    )
