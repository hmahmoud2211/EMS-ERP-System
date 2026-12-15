"""The account security policy and how two policies combine (SECURITY §3.1, §3.9; D-074)."""

import uuid
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.account_policy import DEFAULT_POLICY, AccountPolicies, AccountPolicy


def test_the_defaults_are_securitys() -> None:
    expected = AccountPolicy(
        min_length=12,
        require_upper=False,
        require_lower=False,
        require_digit=False,
        require_symbol=False,
        max_age_days=None,
        history_count=5,
        lockout_threshold=10,
        lockout_minutes=15,
        mfa_required=False,
    )
    assert expected == DEFAULT_POLICY
    assert DEFAULT_POLICY.lockout_duration == timedelta(minutes=15)
    assert DEFAULT_POLICY.max_age is None
    assert AccountPolicy(max_age_days=90).max_age == timedelta(days=90)


def test_the_stricter_policy_takes_each_rule_from_the_stricter_side() -> None:
    first = AccountPolicy(
        min_length=14,
        require_upper=True,
        max_age_days=180,
        history_count=3,
        lockout_threshold=8,
        lockout_minutes=15,
    )
    second = AccountPolicy(
        min_length=12,
        require_digit=True,
        require_lower=True,
        require_symbol=True,
        max_age_days=90,
        history_count=10,
        lockout_threshold=5,
        lockout_minutes=60,
        mfa_required=True,
    )
    expected = AccountPolicy(
        min_length=14,
        require_upper=True,
        require_lower=True,
        require_digit=True,
        require_symbol=True,
        max_age_days=90,
        history_count=10,
        lockout_threshold=5,
        lockout_minutes=60,
        mfa_required=True,
    )
    assert first.stricter(second) == expected
    assert second.stricter(first) == expected


def test_an_expiry_beats_no_expiry() -> None:
    assert DEFAULT_POLICY.stricter(AccountPolicy(max_age_days=365)).max_age_days == 365
    assert AccountPolicy(max_age_days=365).stricter(DEFAULT_POLICY).max_age_days == 365
    assert DEFAULT_POLICY.stricter(DEFAULT_POLICY) == DEFAULT_POLICY


async def test_without_settings_every_account_has_the_defaults(db_session: AsyncSession) -> None:
    policies = AccountPolicies()
    assert await policies.for_user(db_session, uuid.uuid7()) is DEFAULT_POLICY


async def test_an_unknown_account_has_the_defaults(db_session: AsyncSession) -> None:
    class Strict:
        async def for_user(self, _: AsyncSession, __: uuid.UUID) -> AccountPolicy:
            return AccountPolicy(min_length=20)

        async def organization_requires_mfa(self, _: AsyncSession, __: uuid.UUID) -> bool:
            return True

    policies = AccountPolicies(Strict())
    assert await policies.for_user(db_session, None) is DEFAULT_POLICY
    assert (await policies.for_user(db_session, uuid.uuid7())).min_length == 20
