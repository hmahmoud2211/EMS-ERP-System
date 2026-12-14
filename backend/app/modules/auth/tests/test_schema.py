"""Database rules for sessions and refresh tokens."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuthSession, RefreshToken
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
