"""Application-level encryption of stored secrets (SECURITY §8, D-069)."""

import base64
import hashlib
import hmac
import logging
import os

import pytest

from app.core.config import Settings
from app.core.keys import parse_encryption_keys
from app.shared.services.encryption import SealedValueError, SecretBox, secret_box_for

OLD = ("k2025", os.urandom(32))
NEW = ("k2026", os.urandom(32))
CONTEXT = b"mfa_factors.totp:synthetic-user"


def test_seals_and_opens_with_a_fresh_nonce_each_time() -> None:
    box = SecretBox((NEW,))
    first, second = box.seal(b"synthetic secret", CONTEXT), box.seal(b"synthetic secret", CONTEXT)
    assert first != second
    assert b"synthetic secret" not in first
    assert first.startswith(b"k2026\x00")
    assert box.open(first, CONTEXT) == box.open(second, CONTEXT) == b"synthetic secret"


@pytest.mark.parametrize("damage", ["context", "tag", "kid", "truncated", "no-kid"])
def test_refuses_damaged_or_misplaced_values(damage: str) -> None:
    box = SecretBox((NEW,))
    sealed = box.seal(b"synthetic secret", CONTEXT)
    value, context = sealed, CONTEXT
    if damage == "context":
        context = b"mfa_factors.totp:another-user"
    elif damage == "tag":
        value = sealed[:-1] + bytes([sealed[-1] ^ 1])
    elif damage == "kid":
        value = b"unknown" + sealed[len(b"k2026") :]
    elif damage == "truncated":
        value = sealed[:10]
    else:
        value = sealed.split(b"\x00", 1)[1]
    with pytest.raises(SealedValueError):
        box.open(value, context)


def test_a_rotation_keeps_old_values_readable() -> None:
    sealed_before = SecretBox((OLD,)).seal(b"synthetic secret", CONTEXT)
    rotated = SecretBox((NEW, OLD))
    assert rotated.open(sealed_before, CONTEXT) == b"synthetic secret"
    assert rotated.seal(b"x", CONTEXT).startswith(b"k2026\x00")


def test_a_keyed_hash_needs_the_key() -> None:
    """Someone without it can't try a guess, and a rotation keeps the old hashes usable."""
    before = SecretBox((OLD,))
    digest = before.keyed_hash(b"synthetic message")
    assert digest == before.keyed_hash(b"synthetic message")
    assert len(digest) == 32
    assert digest != hashlib.sha256(b"synthetic message").digest()
    assert digest != hmac.digest(OLD[1], b"synthetic message", "sha256")
    assert SecretBox((NEW,)).keyed_hash(b"synthetic message") != digest
    assert not SecretBox((NEW,)).is_hash_of(digest, b"synthetic message")

    rotated = SecretBox((NEW, OLD))
    assert rotated.is_hash_of(digest, b"synthetic message")
    assert not rotated.is_hash_of(digest, b"another message")


def test_parses_keys_and_never_echoes_them() -> None:
    encoded = base64.urlsafe_b64encode(NEW[1]).decode().rstrip("=")
    assert parse_encryption_keys(f"k2026:{encoded}") == (NEW,)
    for raw in ("k2026:short", f"bad kid:{encoded}", f"a:{encoded},a:{encoded}", "nokey"):
        with pytest.raises(ValueError, match="DATA_ENCRYPTION_KEYS") as raised:
            parse_encryption_keys(raw)
        assert encoded not in str(raised.value)


def test_without_keys_development_uses_one_key_per_process(
    settings: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    keyless = settings.model_copy(update={"data_encryption_keys": None})
    with caplog.at_level(logging.WARNING, logger="ems.encryption"):
        box = secret_box_for(keyless)
    sealed = box.seal(b"synthetic secret", CONTEXT)
    assert secret_box_for(keyless).open(sealed, CONTEXT) == b"synthetic secret"
