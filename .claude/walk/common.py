"""Paths and API helpers shared by the walk-through scripts (see README.md).

Everything a run makes (passwords, authenticator secrets, pictures, logs, the app's copy) is kept in
WORK, outside the repository, in files only the owner can read. Nothing here is a secret."""

import base64
import hashlib
import hmac
import json
import os
import struct
import time
import urllib.error
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parent
REPO = KIT.parents[1]
WORK = Path(os.environ.get("EMS_GATE_HOME", Path.home() / ".cache" / "ems-erp-gate"))
WORK.mkdir(mode=0o700, parents=True, exist_ok=True)
# The walk-through's own ports, so the owner's API (8000) and Metro (8081) stay free.
PORT = int(os.environ.get("GATE_PORT", "8010"))
METRO = int(os.environ.get("GATE_METRO_PORT", "8082"))
BASE = f"http://127.0.0.1:{PORT}/api/v1"
LOCALES = REPO / "mobile" / "src" / "localization" / "locales"


def call(method, path, body=None, token=None, org=None, headers=None):
    """One API request: (status, JSON body). Errors come back, they aren't raised."""
    h = {"Content-Type": "application/json", "X-Device-Platform": "ios"} | (headers or {})
    if token:
        h["Authorization"] = "Bearer " + token
    if org:
        h["X-Organization-ID"] = org
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, method=method, headers=h, data=data)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"null")


def keep_secret(name, value):
    """Writes a value for the run in a file only the owner can read, and returns it."""
    path = WORK / name
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text(value)
    return value


def secret(name):
    return (WORK / name).read_text()


def forget(*names):
    for name in names:
        (WORK / name).unlink(missing_ok=True)


def totp(secret_text, at=None):
    """The authenticator's six digits for a base32 secret (RFC 6238)."""
    key = base64.b32decode(secret_text.replace(" ", "").upper() + "=" * (-len(secret_text) % 8))
    counter = int((at or time.time()) // 30)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{number % 1_000_000:06d}"


def password(who):
    """The administrator's password, or the seed's, which every seeded account shares."""
    return secret("admin.pw" if who == "gate-admin" else "seed.pw")


def text(language, key):
    """A translation from the app's own files, such as text('en', 'sales.fields.title')."""
    namespace, *rest = key.split(".")
    path = LOCALES / language / f"{namespace}.json"
    if not path.exists():
        namespace, rest = "common", key.split(".")
        path = LOCALES / language / "common.json"
    data = json.loads(path.read_text())
    for part in rest:
        data = data[part]
    return data
