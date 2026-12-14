"""Time-based one-time passwords (RFC 6238 over RFC 4226), as authenticator apps make them.

SHA-1, 6 digits, and 30-second steps: the parameters every authenticator app supports. A code is
accepted for the current step and one step either side, for clock drift. A step at or before the
last one used is never accepted again, so a code works once (SECURITY §3.7).
"""

import base64
import hashlib
import hmac
import secrets
import struct
from datetime import datetime
from typing import Final
from urllib.parse import quote, urlencode

DIGITS: Final = 6
PERIOD_SECONDS: Final = 30
SECRET_BYTES: Final = 20  # 160 bits, as RFC 4226 recommends.
DRIFT_STEPS: Final = 1


def new_secret() -> bytes:
    return secrets.token_bytes(SECRET_BYTES)


def encode_secret(secret: bytes) -> str:
    """Base32 without padding, the form authenticator apps take."""
    return base64.b32encode(secret).decode("ascii").rstrip("=")


def time_step(at: datetime) -> int:
    return int(at.timestamp()) // PERIOD_SECONDS


def code_at(secret: bytes, step: int) -> str:
    digest = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**DIGITS).zfill(DIGITS)


def matching_step(secret: bytes, code: str, at: datetime, last_used_step: int | None) -> int | None:
    """The step `code` belongs to, if it is within the drift window and newer than the last use."""
    current = time_step(at)
    for step in range(current - DRIFT_STEPS, current + DRIFT_STEPS + 1):
        if last_used_step is not None and step <= last_used_step:
            continue
        if hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


def provisioning_uri(secret: bytes, account: str, issuer: str) -> str:
    """The `otpauth://` URI that the app shows as a QR code."""
    label = quote(f"{issuer}:{account}", safe="@:")
    query = urlencode(
        {
            "secret": encode_secret(secret),
            "issuer": issuer,
            "algorithm": "SHA1",
            "digits": DIGITS,
            "period": PERIOD_SECONDS,
        }
    )
    return f"otpauth://totp/{label}?{query}"
