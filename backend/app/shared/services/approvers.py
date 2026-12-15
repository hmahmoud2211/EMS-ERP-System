"""Approver resolvers: how a workflow step finds who may approve it (D-089, ARCHITECTURE §10).

A module may register its own, such as `projects.project_manager`, with
`registry.approvals.add_resolvers("projects", ...)`. The engine's own (`direct_manager`,
`department_head`, ...) are registered by `approvals`, without a prefix.
"""

import re
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.placement import Placement

# Unprefixed codes are the engine's own; every other module's start with its id.
RESOLVER_CODE_PATTERN: Final = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)?$"
BUILT_IN_OWNER: Final = "approvals"


@dataclass(frozen=True, slots=True)
class ResolutionContext:
    """Whose request a step routes: the requester, and where they work, if they are employed."""

    organization_id: uuid.UUID
    requester_user_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    placement: Placement | None
    # The requester and the preparer: they never approve (SoD-01). A resolver that looks for the
    # nearest approver looks past them.
    excluded_user_ids: frozenset[uuid.UUID]


# The accounts that may approve the step, in any order. The engine removes the requester, the
# preparer, and anyone who can't act in the organization.
type Resolve = Callable[[AsyncSession, ResolutionContext, Any], Awaitable[Sequence[uuid.UUID]]]
# Why a stored configuration can't work in the organization, as a message key, or None.
type CheckConfig = Callable[[AsyncSession, uuid.UUID, Any], Awaitable[str | None]]


async def _always_valid(_: AsyncSession, __: uuid.UUID, ___: Any) -> str | None:
    return None


@dataclass(frozen=True, slots=True)
class ApproverResolver:
    code: str
    # Validates `workflow_steps.resolver_config`; forbids unknown keys.
    config: type[BaseModel]
    resolve: Resolve
    check: CheckConfig = _always_valid

    def __post_init__(self) -> None:
        if not re.fullmatch(RESOLVER_CODE_PATTERN, self.code):
            msg = f"Resolver code {self.code!r} must be `name` or `<module>.<name>`"
            raise ValueError(msg)
