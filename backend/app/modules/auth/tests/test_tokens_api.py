"""Access tokens (SECURITY §3.3): signature, key ring, claims, expiry, and the session check."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import jwt
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError
from app.modules.auth.models import AuthSession
from app.modules.auth.services.tokens import codec_for
from app.modules.auth.tests.api import ME, Tokens, sign_in
from app.modules.users.tests.factories import Account
from tests.support.api import error_code
from tests.support.fixtures import TEST_JWT_KEYS

KEYS = dict(pair.split(":", 1) for pair in TEST_JWT_KEYS.split(","))
INVALID_TOKEN = 'Bearer error="invalid_token"'


def _claims(tokens: Tokens, settings: Settings, **overrides: Any) -> dict[str, Any]:
    original = jwt.decode(tokens.access_token, options={"verify_signature": False})
    now = datetime.now(UTC)
    claims = original | {"iat": now, "exp": now + timedelta(minutes=5)}
    assert claims["iss"] == settings.auth_jwt_issuer
    return {name: value for name, value in (claims | overrides).items() if value is not None}


def _token(claims: dict[str, Any], kid: str = "test-current", key: str | None = None) -> str:
    return jwt.encode(claims, key or KEYS[kid], algorithm="HS256", headers={"kid": kid})


async def _me(client: httpx.AsyncClient, token: str) -> httpx.Response:
    return await client.get(ME, headers={"Authorization": f"Bearer {token}"})


async def test_tokens_carry_the_required_claims_and_no_permissions(
    client: httpx.AsyncClient, settings: Settings, member: Account
) -> None:
    tokens = await sign_in(client, member)
    header = jwt.get_unverified_header(tokens.access_token)
    claims = jwt.decode(tokens.access_token, options={"verify_signature": False})
    assert (header["alg"], header["kid"]) == ("HS256", "test-current")
    assert set(claims) == {"sub", "sid", "iat", "exp", "iss", "aud", "jti"}
    assert (claims["sub"], claims["sid"]) == (str(member.id), str(tokens.session_id))
    assert claims["exp"] - claims["iat"] == settings.auth_access_token_minutes * 60


async def test_an_expired_token_is_reported_as_expired(
    client: httpx.AsyncClient, settings: Settings, member: Account
) -> None:
    tokens = await sign_in(client, member)
    past = datetime.now(UTC) - timedelta(minutes=1)
    response = await _me(client, _token(_claims(tokens, settings, exp=past)))
    assert error_code(response) == (401, "token_expired")
    assert response.headers["WWW-Authenticate"] == INVALID_TOKEN


async def test_a_retired_key_still_verifies_during_a_rotation(
    client: httpx.AsyncClient, settings: Settings, member: Account
) -> None:
    tokens = await sign_in(client, member)
    response = await _me(client, _token(_claims(tokens, settings), kid="test-previous"))
    assert response.status_code == 200


@pytest.mark.parametrize(
    "forge",
    [
        "tampered",
        "unknown-kid",
        "wrong-key",
        "wrong-audience",
        "wrong-issuer",
        "no-jti",
        "no-sid",
        "alg-none",
        "garbage",
    ],
)
async def test_rejects_forged_and_malformed_tokens(
    client: httpx.AsyncClient, settings: Settings, member: Account, forge: str
) -> None:
    tokens = await sign_in(client, member)
    claims = _claims(tokens, settings)
    forged = {
        "tampered": tokens.access_token[:-4]
        + ("AAAA" if tokens.access_token[-4:] != "AAAA" else "BBBB"),
        "unknown-kid": _token(claims, kid="other", key=KEYS["test-current"]),
        "wrong-key": _token(claims, key="x" * 48),
        "wrong-audience": _token(claims | {"aud": "another-api"}),
        "wrong-issuer": _token(claims | {"iss": "someone-else"}),
        "no-jti": _token(_claims(tokens, settings, jti=None)),
        "no-sid": _token(_claims(tokens, settings, sid=None)),
        "alg-none": jwt.encode(claims, None, algorithm="none", headers={"kid": "test-current"}),
        "garbage": "not.a.token",
    }[forge]
    response = await _me(client, forged)
    assert error_code(response) == (401, "token_invalid")
    assert response.headers["WWW-Authenticate"] == INVALID_TOKEN


async def test_a_token_of_an_ended_session_is_refused(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    tokens = await sign_in(client, member)
    statement = update(AuthSession).where(AuthSession.id == tokens.session_id)
    await db_session.execute(statement.values(revoked_at=datetime.now(UTC), revoked_reason="admin"))
    await db_session.commit()
    assert error_code(await client.get(ME, headers=tokens.headers)) == (401, "token_invalid")


async def test_a_token_naming_someone_elses_session_is_refused(
    client: httpx.AsyncClient, settings: Settings, member: Account, admin: Account
) -> None:
    mine = await sign_in(client, member)
    theirs = await sign_in(client, admin)
    claims = _claims(mine, settings, sid=str(theirs.session_id))
    assert error_code(await _me(client, _token(claims))) == (401, "token_invalid")


@pytest.mark.parametrize("header", [None, "Basic c3ludGhldGljOnRlc3Q=", "Bearer ", "Token abc"])
async def test_requests_without_a_bearer_token_need_authentication(
    client: httpx.AsyncClient, header: str | None
) -> None:
    headers = {"Authorization": header} if header is not None else {}
    response = await client.get(ME, headers=headers)
    assert error_code(response) == (401, "authentication_required")
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_without_configured_keys_a_random_key_is_used(settings: Settings) -> None:
    """Development and tests only; the settings refuse it in staging and production."""
    keyless = settings.model_copy(update={"auth_jwt_keys": None})
    codec = codec_for(keyless)
    token = codec.issue(uuid.uuid7(), uuid.uuid7()).token
    assert jwt.get_unverified_header(token)["kid"] == "ephemeral"
    assert codec.decode(token).user_id is not None
    with pytest.raises(AppError) as raised:
        codec_for(settings).decode(token)
    assert raised.value.code == "token_invalid"
