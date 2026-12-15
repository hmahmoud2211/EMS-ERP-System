"""The engine's own approver resolvers (ARCHITECTURE §10, D-089), registered without a prefix.

- `direct_manager` and `manager_level`: the requester's line manager, or the one `level` steps up.
- `department_head`: the head of the requester's department, or of the nearest department above it
  whose head is someone else.
- `role_in_scope`: the holders of a role. With `branch` or `department`, those assigned nearest the
  requester win, and the organization's holders are the fallback.
- `specific_user`: one named account.

They read the reporting line and role assignments through `employees` and `access`. Someone with no
employee record has no manager or department, so those resolvers find nobody for them.
"""

import uuid
from collections.abc import Sequence
from enum import StrEnum
from typing import Final

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import AssignmentScope, RoleHolder, role_exists, role_holders
from app.modules.approvals.models import WorkflowStep
from app.modules.employees.interface import department_head_accounts, manager_accounts
from app.modules.users.interface import UserSummary, active_internal_user_ids, user_summaries
from app.shared.services.approvers import ApproverResolver, ResolutionContext

MAX_MANAGER_LEVEL: Final = 10
SPECIFIC_USER: Final = "specific_user"


class NoConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ManagerLevelConfig(NoConfig):
    level: int = Field(ge=1, le=MAX_MANAGER_LEVEL)


class RoleScope(StrEnum):
    ORGANIZATION = "organization"
    BRANCH = "branch"
    DEPARTMENT = "department"


class RoleInScopeConfig(NoConfig):
    role: str = Field(pattern=r"^[a-z][a-z0-9_]{1,59}$", examples=["finance_manager"])
    scope: RoleScope = RoleScope.ORGANIZATION


class SpecificUserConfig(NoConfig):
    user_id: uuid.UUID


def _nearest_departments(context: ResolutionContext) -> list[uuid.UUID]:
    """The requester's department, then each one above it up to the root."""
    if context.placement is None:
        return []
    path = context.placement.department_path.strip("/").split("/")
    return [uuid.UUID(part) for part in reversed(path) if part]


async def _manager(
    session: AsyncSession, context: ResolutionContext, level: int
) -> list[uuid.UUID]:
    if context.placement is None:
        return []
    accounts = await manager_accounts(
        session, context.organization_id, context.placement.employee_id
    )
    account = accounts[level - 1] if len(accounts) >= level else None
    return [account] if account is not None else []


async def _direct_manager(
    session: AsyncSession, context: ResolutionContext, _: NoConfig
) -> Sequence[uuid.UUID]:
    return await _manager(session, context, 1)


async def _manager_level(
    session: AsyncSession, context: ResolutionContext, config: ManagerLevelConfig
) -> Sequence[uuid.UUID]:
    return await _manager(session, context, config.level)


async def _department_head(
    session: AsyncSession, context: ResolutionContext, _: NoConfig
) -> Sequence[uuid.UUID]:
    departments = _nearest_departments(context)
    heads = await department_head_accounts(session, context.organization_id, departments)
    for department_id in departments:
        head = heads.get(department_id)
        if head is not None and head not in context.excluded_user_ids:
            return [head]
    return []


def _eligible(holders: list[RoleHolder], context: ResolutionContext) -> list[RoleHolder]:
    return [holder for holder in holders if holder.user_id not in context.excluded_user_ids]


async def _role_in_scope(
    session: AsyncSession, context: ResolutionContext, config: RoleInScopeConfig
) -> Sequence[uuid.UUID]:
    organization_id, placement = context.organization_id, context.placement
    if config.scope is not RoleScope.ORGANIZATION and placement is not None:
        if config.scope is RoleScope.BRANCH:
            kind, nearest = AssignmentScope.BRANCH, [placement.branch_id]
        else:
            kind, nearest = AssignmentScope.DEPARTMENT, _nearest_departments(context)
        holders = _eligible(
            await role_holders(session, organization_id, config.role, kind, nearest), context
        )
        for scope_id in nearest:
            found = [holder.user_id for holder in holders if holder.scope_id == scope_id]
            if found:
                return found
    everywhere = await role_holders(
        session, organization_id, config.role, AssignmentScope.ORGANIZATION
    )
    return [holder.user_id for holder in _eligible(everywhere, context)]


async def _specific_user(
    _: AsyncSession, __: ResolutionContext, config: SpecificUserConfig
) -> Sequence[uuid.UUID]:
    return [config.user_id]


async def _role_is_known(
    session: AsyncSession, organization_id: uuid.UUID, config: RoleInScopeConfig
) -> str | None:
    if await role_exists(session, organization_id, config.role):
        return None
    return "errors.approvals.resolver_unknown_role"


async def _user_can_approve(
    session: AsyncSession, _: uuid.UUID, config: SpecificUserConfig
) -> str | None:
    if await active_internal_user_ids(session, [config.user_id]):
        return None
    return "errors.approvals.resolver_unknown_user"


async def named_approvers(
    session: AsyncSession, steps: Sequence[WorkflowStep]
) -> dict[uuid.UUID, UserSummary]:
    """Who each `specific_user` step names, by step id, for whoever reads the workflow (D-096)."""
    named = {
        step.id: SpecificUserConfig.model_validate(step.resolver_config).user_id
        for step in steps
        if step.resolver_type == SPECIFIC_USER
    }
    people = await user_summaries(session, set(named.values()))
    return {step_id: people[user_id] for step_id, user_id in named.items() if user_id in people}


BUILT_IN_RESOLVERS: Final = (
    ApproverResolver("direct_manager", NoConfig, _direct_manager),
    ApproverResolver("manager_level", ManagerLevelConfig, _manager_level),
    ApproverResolver("department_head", NoConfig, _department_head),
    ApproverResolver("role_in_scope", RoleInScopeConfig, _role_in_scope, _role_is_known),
    ApproverResolver(SPECIFIC_USER, SpecificUserConfig, _specific_user, _user_can_approve),
)
