"""The kernel's `SecurityPolicies`: each organization's stored policy (SECURITY §3, D-074).

An account follows the strictest policy among the organizations it belongs to; an organization
without its own policy counts with the defaults. MFA follows the organization being acted in.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import PasswordPolicy
from app.shared.registries import ModuleRegistry
from app.shared.services.account_policy import DEFAULT_POLICY, AccountPolicy
from app.shared.services.membership import Memberships

_RULES = (
    "min_length",
    "require_upper",
    "require_lower",
    "require_digit",
    "require_symbol",
    "max_age_days",
    "history_count",
    "lockout_threshold",
    "lockout_minutes",
    "mfa_required",
)


def policy_of(record: PasswordPolicy | None) -> AccountPolicy:
    if record is None:
        return DEFAULT_POLICY
    return AccountPolicy(**{rule: getattr(record, rule) for rule in _RULES})


def record_values(policy: AccountPolicy) -> dict[str, object]:
    return {rule: getattr(policy, rule) for rule in _RULES}


class StoredPolicies:
    def __init__(self, registry: ModuleRegistry) -> None:
        # Read at call time: `employees` and `access` register their memberships first or later.
        self.registry = registry

    async def for_user(self, session: AsyncSession, user_id: uuid.UUID) -> AccountPolicy:
        memberships = Memberships(tuple(self.registry.membership_queries))
        organization_ids = await memberships.organizations_of(session, user_id)
        if not organization_ids:
            return DEFAULT_POLICY
        statement = select(PasswordPolicy).where(
            PasswordPolicy.organization_id.in_(organization_ids)
        )
        records = list((await session.execute(statement)).scalars())
        policy = DEFAULT_POLICY if len(records) < len(organization_ids) else policy_of(records[0])
        for record in records:
            policy = policy.stricter(policy_of(record))
        return policy

    async def organization_requires_mfa(
        self, session: AsyncSession, organization_id: uuid.UUID
    ) -> bool:
        statement = select(PasswordPolicy.mfa_required).where(
            PasswordPolicy.organization_id == organization_id
        )
        return bool((await session.execute(statement)).scalar_one_or_none())
