"""Usage checks: whether records of other modules still depend on a record (ARCHITECTURE §6.3).

A module can't import the modules above it. So before a record is deactivated, its owner asks the
checks that higher modules registered for it. For example, `employees` registers a check that a
department has no current employees, and `organizations` asks it without importing `employees`.

Asking takes the organization's usage lock, and a module takes the same lock (`lock_usage`) before
it checks that a record it starts to use is active. So a deactivation and a new use can't both
pass: whichever runs second sees the other.
"""

import uuid
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Annotated, Final

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.registries import get_registry
from app.shared.services.locks import lock_for_transaction

USAGE_LOCK: Final = "shared.usage"

# (session, organization id, record id) -> True while records that depend on it are in use.
type UsageCheck = Callable[[AsyncSession, uuid.UUID, uuid.UUID], Awaitable[bool]]


@dataclass(frozen=True)
class UsageChecks:
    checks: Mapping[str, Sequence[UsageCheck]]

    async def in_use(
        self, session: AsyncSession, target: str, organization_id: uuid.UUID, record_id: uuid.UUID
    ) -> bool:
        """True when any check registered for `target` (`<module>.<resource>`) finds a user.

        Holds the organization's usage lock until the transaction ends, so the answer stays true
        until the caller has acted on it.
        """
        await lock_usage(session, organization_id)
        for check in self.checks.get(target, ()):
            if await check(session, organization_id, record_id):
                return True
        return False


async def lock_usage(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """Take before checking that records you start to use are active (see the module docstring)."""
    await lock_for_transaction(session, USAGE_LOCK, organization_id)


def get_usage_checks(request: Request) -> UsageChecks:
    return UsageChecks(get_registry(request.app).usage_checks)


ActiveUsage = Annotated[UsageChecks, Depends(get_usage_checks)]
