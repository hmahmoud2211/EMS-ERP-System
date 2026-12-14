"""Parsing key rings from settings: `kid:value` pairs separated by commas, the first one current.

Errors never include a key. Rotation adds a new pair in front and keeps the old ones for as long
as data or tokens made with them must still be read.
"""

import base64
import binascii
import re
from typing import Final

_KEY_ID: Final = re.compile(r"[A-Za-z0-9_-]{1,32}")
# HS256 keys need at least 256 bits; 32 random URL-safe characters carry about 190.
_MIN_SECRET_LENGTH: Final = 43
ENCRYPTION_KEY_BYTES: Final = 32


def _pairs(raw: str, setting: str) -> list[tuple[str, str]]:
    pairs = [pair.strip().partition(":") for pair in raw.split(",")]
    keys = [(kid, value) for kid, _, value in pairs]
    if not all(_KEY_ID.fullmatch(kid) for kid, _ in keys):
        msg = f"{setting} must be kid:key pairs; a kid has up to 32 letters, digits, - or _"
        raise ValueError(msg)
    if len({kid for kid, _ in keys}) != len(keys):
        msg = f"{setting} has a repeated key id"
        raise ValueError(msg)
    return keys


def parse_signing_keys(raw: str) -> tuple[tuple[str, str], ...]:
    """`AUTH_JWT_KEYS`: each secret at least 43 characters."""
    keys = _pairs(raw, "AUTH_JWT_KEYS")
    if any(len(secret) < _MIN_SECRET_LENGTH for _, secret in keys):
        msg = "AUTH_JWT_KEYS must be kid:secret pairs, each secret at least 43 characters"
        raise ValueError(msg)
    return tuple(keys)


def parse_encryption_keys(raw: str) -> tuple[tuple[str, bytes], ...]:
    """`DATA_ENCRYPTION_KEYS`: each key 32 random bytes in URL-safe base64 (AES-256)."""
    keys: list[tuple[str, bytes]] = []
    for kid, encoded in _pairs(raw, "DATA_ENCRYPTION_KEYS"):
        try:
            key = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        except binascii.Error, ValueError:
            key = b""
        if len(key) != ENCRYPTION_KEY_BYTES:
            msg = "DATA_ENCRYPTION_KEYS must be kid:key pairs, each key 32 bytes in base64url"
            raise ValueError(msg)
        keys.append((kid, key))
    return tuple(keys)
