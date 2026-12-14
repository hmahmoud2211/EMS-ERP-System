"""Application-level encryption for stored secrets, such as TOTP seeds (SECURITY §8, D-069).

AES-256-GCM with a key ring from `DATA_ENCRYPTION_KEYS`. A sealed value is
`kid ‖ 0x00 ‖ 12-byte nonce ‖ ciphertext and tag`, so a key rotation can still open old values.
Each value is bound to a context, such as the owning row's id: a sealed value copied to another
row does not open there.
"""

import logging
import os
from functools import cache

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings

logger = logging.getLogger("ems.encryption")

_NONCE_BYTES = 12
_SEPARATOR = b"\x00"


class SealedValueError(Exception):
    """A sealed value is damaged, was sealed for another context, or its key is gone."""


class SecretBox:
    def __init__(self, keys: tuple[tuple[str, bytes], ...]) -> None:
        if not keys:
            msg = "SecretBox needs at least one key"
            raise ValueError(msg)
        self._current = keys[0][0]
        self._keys = {kid: AESGCM(key) for kid, key in keys}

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
