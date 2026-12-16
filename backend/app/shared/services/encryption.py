"""Application-level encryption for stored secrets, such as TOTP seeds (SECURITY §8, D-069).

AES-256-GCM with a key ring from `DATA_ENCRYPTION_KEYS`. A sealed value is
`kid ‖ 0x00 ‖ 12-byte nonce ‖ ciphertext and tag`, so a key rotation can still open old values.
Each value is bound to a context, such as the owning row's id: a sealed value copied to another
row does not open there.

The same keys make keyed hashes: a plain SHA-256 of something with few possible values, such as a
national ID, gives it away to whoever tries them all.
"""

import hmac
import logging
import os
from functools import cache

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings

logger = logging.getLogger("ems.encryption")

_NONCE_BYTES = 12
_SEPARATOR = b"\x00"
# Encryption and hashing never use the same key: each hash key is derived with this label.
_HASH_KEY_LABEL = b"ems:keyed-hash"


class SealedValueError(Exception):
    """A sealed value is damaged, was sealed for another context, or its key is gone."""


class SecretBox:
    def __init__(self, keys: tuple[tuple[str, bytes], ...]) -> None:
        if not keys:
            msg = "SecretBox needs at least one key"
            raise ValueError(msg)
        self._current = keys[0][0]
        self._keys = {kid: AESGCM(key) for kid, key in keys}
        self._hash_keys = [hmac.digest(key, _HASH_KEY_LABEL, "sha256") for _, key in keys]

    def seal(self, plaintext: bytes, context: bytes) -> bytes:
        nonce = os.urandom(_NONCE_BYTES)
        ciphertext = self._keys[self._current].encrypt(nonce, plaintext, context)
        return self._current.encode() + _SEPARATOR + nonce + ciphertext

    def open(self, sealed: bytes, context: bytes) -> bytes:
        kid, separator, rest = sealed.partition(_SEPARATOR)
        cipher = self._keys.get(kid.decode("ascii", errors="replace"))
        if not separator or cipher is None or len(rest) <= _NONCE_BYTES:
            raise SealedValueError
        try:
            return cipher.decrypt(rest[:_NONCE_BYTES], rest[_NONCE_BYTES:], context)
        except InvalidTag as error:
            raise SealedValueError from error

    def keyed_hash(self, message: bytes) -> bytes:
        """An HMAC-SHA256 with the current key: 32 bytes."""
        return hmac.digest(self._hash_keys[0], message, "sha256")

    def is_hash_of(self, digest: bytes, message: bytes) -> bool:
        """With any key of the ring, so a rotation keeps old hashes usable."""
        hashes = [hmac.digest(key, message, "sha256") for key in self._hash_keys]
        return any(hmac.compare_digest(digest, candidate) for candidate in hashes)


@cache
def _ephemeral_box() -> SecretBox:
    logger.warning(
        "DATA_ENCRYPTION_KEYS is not set: secrets sealed now can't be opened after a restart"
    )
    return SecretBox((("ephemeral", AESGCM.generate_key(bit_length=256)),))


def secret_box_for(settings: Settings) -> SecretBox:
    """The configured key ring; a per-process key in development and tests when none is set."""
    keys = settings.encryption_keys
    return SecretBox(keys) if keys else _ephemeral_box()
