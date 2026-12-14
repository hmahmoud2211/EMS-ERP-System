"""Database rules for accounts: lower-case unique emails and allowlisted values."""

import uuid
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import MfaFactor, MfaRecoveryCode, User
from app.modules.users.tests.factories import UserFactory
from tests.support.constraints import insert, violated_constraint


def _user(**overrides: Any) -> User:
    values: dict[str, Any] = {
        "id": uuid.uuid7(),
        "email": f"schema-{uuid.uuid7()}@example.test",
        "display_name": "Synthetic Schema User",
    }
    return User(**(values | overrides))


async def test_emails_are_unique_in_lower_case(db_session: AsyncSession) -> None:
    await insert(db_session, _user(email="same@example.test"))
    duplicate = await violated_constraint(db_session, _user(email="same@example.test"))
    assert duplicate == "uq_users_email"
    upper = await violated_constraint(db_session, _user(email="Upper@Example.test"))
    assert upper == "ck_users_email_lower_case"


@pytest.mark.parametrize(
    ("column", "value"),
    [("status", "locked"), ("user_type", "robot"), ("preferred_locale", "fr")],
)
async def test_allowlisted_values(db_session: AsyncSession, column: str, value: str) -> None:
    violated = await violated_constraint(db_session, _user(**{column: value}))
    assert violated == f"ck_users_{column}"


async def test_failure_counts_are_never_negative(db_session: AsyncSession) -> None:
    violated = await violated_constraint(db_session, _user(failed_login_count=-1))
    assert violated == "ck_users_failed_login_count_not_negative"


async def test_second_factor_rules(db_session: AsyncSession, users: UserFactory) -> None:
    user = await users.create(db_session)
    unknown = MfaFactor(user_id=user.id, factor_type="sms", secret_encrypted=b"x")
    assert await violated_constraint(db_session, unknown) == "ck_mfa_factors_factor_type"
    db_session.add(MfaFactor(user_id=user.id, factor_type="totp", secret_encrypted=b"x"))
    await db_session.flush()
    second = MfaFactor(user_id=user.id, factor_type="totp", secret_encrypted=b"y")
    assert await violated_constraint(db_session, second) == "uq_mfa_factors_user_id_factor_type"


async def test_recovery_codes_store_unique_sha256_hashes(
    db_session: AsyncSession, users: UserFactory
) -> None:
    user = await users.create(db_session)
    short = MfaRecoveryCode(user_id=user.id, code_hash=b"short")
    assert await violated_constraint(db_session, short) == "ck_mfa_recovery_codes_code_hash_sha256"
    db_session.add(MfaRecoveryCode(user_id=user.id, code_hash=b"h" * 32))
    await db_session.flush()
    same = MfaRecoveryCode(user_id=user.id, code_hash=b"h" * 32)
    assert await violated_constraint(db_session, same) == "uq_mfa_recovery_codes_user_id_code_hash"
