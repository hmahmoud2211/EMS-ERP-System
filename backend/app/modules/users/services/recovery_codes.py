"""Single-use recovery codes, for when the authenticator app is lost (SECURITY §3.7).

Ten codes of 16 characters (about 78 bits each) from an alphabet without look-alike characters,
shown once as `XXXX-XXXX-XXXX-XXXX`. With that much entropy a SHA-256 hash is enough to store them.
Case, spaces, and dashes are ignored when a code is typed.
"""

import hashlib
import re
import secrets
from typing import Final

COUNT: Final = 10
_ALPHABET: Final = "ABCDEFGHJKMNPQRSTVWXYZ23456789"
_GROUPS: Final = 4
_GROUP_LENGTH: Final = 4
_SEPARATORS: Final = re.compile(r"[\s-]+")


def new_codes() -> list[str]:
    return ["-".join(_group() for _ in range(_GROUPS)) for _ in range(COUNT)]


def _group() -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(_GROUP_LENGTH))


def normalize(code: str) -> str:
    return _SEPARATORS.sub("", code).upper()


def looks_like_recovery_code(code: str) -> bool:
    return len(normalize(code)) == _GROUPS * _GROUP_LENGTH


def hash_code(code: str) -> bytes:
    return hashlib.sha256(normalize(code).encode()).digest()
