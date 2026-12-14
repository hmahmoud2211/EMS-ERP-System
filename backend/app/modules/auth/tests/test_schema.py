"""Database rules for sessions, refresh tokens, and one-time email tokens."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import (
    AuthSession,
    EmailVerificationToken,
    MfaChallenge,
    PasswordResetToken,
    RefreshToken,
)
from app.modules.users.tests.factories import Account
from tests.support.constraints import violated_constraint

NOW = datetime.now(UTC)


def _session(user_id: uuid.UUID, **overrides: Any) -> AuthSession:
    values: dict[str, Any] = {
        "id": uuid.uuid7(),
        "user_id": user_id,
        "last_seen_at": NOW,
        "expires_at": NOW + timedelta(days=1),
    }
    return AuthSession(**(values | overrides))


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"revoked_at": NOW}, "ck_auth_sessions_revocation_has_reason"),
        ({"revoked_reason": "logout"}, "ck_auth_sessions_revocation_has_reason"),
        ({"revoked_at": NOW, "revoked_reason": "bored"}, "ck_auth_sessions_revoked_reason"),
        ({"platform": "windows"}, "ck_auth_sessions_platform"),
    ],
    ids=["no-reason", "reason-only", "unknown-reason", "platform"],
)
async def test_session_rules(
    db_session: AsyncSession, member: Account, overrides: dict[str, Any], constraint: str
) -> None:
    assert await violated_constraint(db_session, _session(member.id, **overrides)) == constraint


async def test_refresh_tokens_store_a_sha256_hash(
    db_session: AsyncSession, member: Account
) -> None:
    session = _session(member.id)
    db_session.add(session)
    await db_session.flush()
    token = RefreshToken(session_id=session.id, token_hash=b"short", issued_at=NOW, expires_at=NOW)
    assert await violated_constraint(db_session, token) == "ck_refresh_tokens_token_hash_sha256"


async def test_email_tokens_store_a_unique_sha256_hash(
    db_session: AsyncSession, member: Account
) -> None:
    reset = PasswordResetToken(user_id=member.id, token_hash=b"short", expires_at=NOW)
    assert (
        await violated_constraint(db_session, reset) == "ck_password_reset_tokens_token_hash_sha256"
    )
    first = PasswordResetToken(user_id=member.id, token_hash=b"h" * 32, expires_at=NOW)
    db_session.add(first)
    await db_session.flush()
    second = PasswordResetToken(user_id=member.id, token_hash=b"h" * 32, expires_at=NOW)
    assert await violated_constraint(db_session, second) == "uq_password_reset_tokens_token_hash"
    verification = EmailVerificationToken(
        user_id=member.id, email=member.email, token_hash=b"short", expires_at=NOW
    )
    assert (
        await violated_constraint(db_session, verification)
        == "ck_email_verification_tokens_token_hash_sha256"
    )


async def test_a_challenge_allows_at_most_five_attempts(
    db_session: AsyncSession, member: Account
) -> None:
    challenge = MfaChallenge(
        user_id=member.id,
        token_hash=b"c" * 32,
        expires_at=NOW,
        password_change_required=False,
        attempts=6,
    )
    assert (
        await violated_constraint(db_session, challenge) == "ck_auth_mfa_challenges_attempts_range"
    )
