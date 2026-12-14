"""Sign-in and refresh rate limits (API_CONVENTIONS §18): per identifier, per IP, per session."""

import uuid

import httpx

from app.modules.auth.tests.api import login, refresh, sign_in, tokens_of
from app.modules.users.tests.factories import Account
from tests.support.api import error_code


async def test_five_attempts_per_identifier_a_minute(
    client: httpx.AsyncClient, member: Account
) -> None:
    for _ in range(5):
        assert error_code(await login(client, member.email, "wrong-pass-phrase"))[0] == 401
    limited = await login(client, member.email)
    assert error_code(limited) == (429, "rate_limited")
    assert limited.headers["RateLimit-Limit"] == "5"
    assert limited.headers["RateLimit-Remaining"] == "0"
    assert 0 < int(limited.headers["Retry-After"]) <= 60
    # The identifier is limited, not the address: another account still gets an answer.
    assert error_code(await login(client, f"other-{uuid.uuid7()}@example.test"))[0] == 401


async def test_twenty_attempts_per_address_a_minute(client: httpx.AsyncClient) -> None:
    for _ in range(20):
        response = await login(client, f"nobody-{uuid.uuid7()}@example.test")
        assert error_code(response)[0] == 401
    limited = await login(client, f"nobody-{uuid.uuid7()}@example.test")
    assert error_code(limited) == (429, "rate_limited")
    assert limited.headers["RateLimit-Limit"] == "20"


async def test_thirty_refreshes_per_session_a_minute(
    client: httpx.AsyncClient, member: Account
) -> None:
    tokens = await sign_in(client, member)
    for _ in range(30):
        tokens = tokens_of(await refresh(client, tokens.refresh_token))
    assert error_code(await refresh(client, tokens.refresh_token)) == (429, "rate_limited")
