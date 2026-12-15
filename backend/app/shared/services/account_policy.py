"""The security policy an account follows (SECURITY §3.1, §3.7, §3.9; D-074).

The defaults are SECURITY's. An organization may set its own policy (`settings`):

- An account belongs to every organization it works in, so its password, history, expiry, and
  lockout follow the strictest policy among them (`for_user`).
- MFA is required while acting in an organization whose policy requires it
  (`organization_requires_mfa`), just as a role can require it.

Without the `settings` module, every account has the defaults.
"""

import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated, Final, Protocol

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.registries import get_registry

# The limits an organization's policy must stay within. The minimum length can't go below 10, and
# locks are never permanent (SECURITY §3.1, §3.9).
MIN_LENGTH_RANGE: Final = (10, 128)
HISTORY_RANGE: Final = (1, 24)
LOCKOUT_THRESHOLD_RANGE: Final = (3, 10)
LOCKOUT_MINUTES_RANGE: Final = (15, 1440)
MAX_AGE_DAYS_RANGE: Final = (30, 730)


@dataclass(frozen=True)
class AccountPolicy:
    min_length: int = 12
    require_upper: bool = False
    require_lower: bool = False
    require_digit: bool = False
    require_symbol: bool = False
    max_age_days: int | None = None
    history_count: int = 5
    lockout_threshold: int = 10
    lockout_minutes: int = 15
    mfa_required: bool = False

    @property
    def lockout_duration(self) -> timedelta:
        return timedelta(minutes=self.lockout_minutes)

    @property
    def max_age(self) -> timedelta | None:
        return timedelta(days=self.max_age_days) if self.max_age_days is not None else None

    def stricter(self, other: AccountPolicy) -> AccountPolicy:
        """The stricter of the two, rule by rule."""
        ages = [age for age in (self.max_age_days, other.max_age_days) if age is not None]
        return AccountPolicy(
            min_length=max(self.min_length, other.min_length),
            require_upper=self.require_upper or other.require_upper,
            require_lower=self.require_lower or other.require_lower,
            require_digit=self.require_digit or other.require_digit,
            require_symbol=self.require_symbol or other.require_symbol,
            max_age_days=min(ages) if ages else None,
            history_count=max(self.history_count, other.history_count),
            lockout_threshold=min(self.lockout_threshold, other.lockout_threshold),
            lockout_minutes=max(self.lockout_minutes, other.lockout_minutes),
            mfa_required=self.mfa_required or other.mfa_required,
        )


DEFAULT_POLICY: Final = AccountPolicy()


class SecurityPolicies(Protocol):
    """Registered by `settings`."""

    async def for_user(self, session: AsyncSession, user_id: uuid.UUID) -> AccountPolicy: ...

    async def organization_requires_mfa(
        self, session: AsyncSession, organization_id: uuid.UUID
    ) -> bool: ...


@dataclass(frozen=True)
class AccountPolicies:
    policies: SecurityPolicies | None = None

    async def for_user(self, session: AsyncSession, user_id: uuid.UUID | None) -> AccountPolicy:
        """The defaults for an unknown account, or without the `settings` module."""
        if self.policies is None or user_id is None:
            return DEFAULT_POLICY
        return await self.policies.for_user(session, user_id)


def get_account_policies(request: Request) -> AccountPolicies:
    return AccountPolicies(get_registry(request.app).security_policies)


AccountPoliciesDependency = Annotated[AccountPolicies, Depends(get_account_policies)]
