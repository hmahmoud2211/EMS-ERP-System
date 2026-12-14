"""TOTP (RFC 6238) and recovery codes."""

from base64 import b32encode
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest

from app.modules.users.services import recovery_codes, totp

# RFC 6238 Appendix B, SHA-1: the low six digits of the published eight-digit values.
RFC_SECRET = b"12345678901234567890"
# A fixed instant keeps the drift tests deterministic: six-digit codes of nearby steps can collide.
FIXED_NOW = datetime.fromtimestamp(1111111111, UTC)


@pytest.mark.parametrize(
    ("unix_time", "expected"),
    [
        (59, "287082"),
        (1111111109, "081804"),
        (1111111111, "050471"),
        (1234567890, "005924"),
        (2000000000, "279037"),
        (20000000000, "353130"),
    ],
)
def test_matches_the_rfc_6238_test_vectors(unix_time: int, expected: str) -> None:
    at = datetime.fromtimestamp(unix_time, UTC)
    assert totp.code_at(RFC_SECRET, totp.time_step(at)) == expected


def test_accepts_one_step_of_drift_either_way_and_no_more() -> None:
    now = FIXED_NOW
    current = totp.time_step(now)
    nearby = {totp.code_at(RFC_SECRET, current + offset) for offset in range(-2, 3)}
    assert len(nearby) == 5
    for offset in (-1, 0, 1):
        code = totp.code_at(RFC_SECRET, current + offset)
        assert totp.matching_step(RFC_SECRET, code, now, None) == current + offset
    for offset in (-2, 2):
        code = totp.code_at(RFC_SECRET, current + offset)
        assert totp.matching_step(RFC_SECRET, code, now, None) is None


def test_never_accepts_a_step_at_or_before_the_last_one_used() -> None:
    now = FIXED_NOW
    current = totp.time_step(now)
    code = totp.code_at(RFC_SECRET, current)
    assert totp.matching_step(RFC_SECRET, code, now, last_used_step=current) is None
    assert totp.matching_step(RFC_SECRET, code, now, last_used_step=current + 1) is None
    assert totp.matching_step(RFC_SECRET, code, now, last_used_step=current - 1) == current
    later = now + timedelta(seconds=totp.PERIOD_SECONDS)
    assert totp.matching_step(RFC_SECRET, code, later, last_used_step=current) is None


def test_the_provisioning_uri_carries_what_authenticator_apps_need() -> None:
    uri = totp.provisioning_uri(RFC_SECRET, "someone@example.test", "EMS ERP")
    parts = urlsplit(uri)
    assert (parts.scheme, parts.netloc, parts.path) == (
        "otpauth",
        "totp",
        "/EMS%20ERP:someone@example.test",
    )
    query = {key: values[0] for key, values in parse_qs(parts.query).items()}
    assert query == {
        "secret": b32encode(RFC_SECRET).decode().rstrip("="),
        "issuer": "EMS ERP",
        "algorithm": "SHA1",
        "digits": "6",
        "period": "30",
    }


def test_new_secrets_are_random_and_long_enough() -> None:
    secrets = {totp.new_secret() for _ in range(20)}
    assert len(secrets) == 20
    assert all(len(secret) == 20 for secret in secrets)


def test_recovery_codes_are_unique_readable_and_hashed_loosely() -> None:
    codes = recovery_codes.new_codes()
    assert len(codes) == len(set(codes)) == recovery_codes.COUNT
    for code in codes:
        groups = code.split("-")
        assert [len(group) for group in groups] == [4, 4, 4, 4]
        assert not set("".join(groups)) & set("01ILOU")
    code = codes[0]
    typed = f"  {code.lower().replace('-', ' ')} "
    assert recovery_codes.looks_like_recovery_code(typed)
    assert recovery_codes.hash_code(typed) == recovery_codes.hash_code(code)
    assert len(recovery_codes.hash_code(code)) == 32
    assert not recovery_codes.looks_like_recovery_code("123456")
