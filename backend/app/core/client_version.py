"""The app-version check (API_CONVENTIONS §1, SECURITY §19; D-074).

The mobile app sends `X-Client-Version` (semver) and `X-Client-Platform` (`ios` or `android`) on
every API call. A version below the platform's configured minimum gets `426
client_upgrade_required`, and the app asks the user to update. A request without both headers is
served in development and tests only; staging and production refuse it the same way. A malformed
version or an unknown platform is `400 malformed_request`. The platform is case-insensitive.
"""

import re
from enum import StrEnum
from typing import Final

from starlette.datastructures import Headers

from app.core.config import SEMVER_PATTERN, Environment, Settings
from app.core.exceptions import ErrorCode

_SEMVER = re.compile(SEMVER_PATTERN)
# Swagger UI and the schema stay reachable from a browser where they are served (D-049).
EXEMPT_PATHS: Final = frozenset({"/api/v1/docs", "/api/v1/openapi.json"})
_UNVERSIONED_ALLOWED: Final = frozenset({Environment.DEVELOPMENT, Environment.TEST})


class ClientPlatform(StrEnum):
    IOS = "ios"
    ANDROID = "android"


def parse_version(value: str) -> tuple[int, int, int] | None:
    """The release numbers of a semver string; a pre-release counts as its release."""
    if not _SEMVER.fullmatch(value):
        return None
    core = re.split(r"[-+]", value, maxsplit=1)[0]
    major, minor, patch = (int(part) for part in core.split("."))
    return major, minor, patch


def _minimum(settings: Settings, platform: ClientPlatform) -> str | None:
    if platform is ClientPlatform.IOS:
        return settings.client_min_version_ios
    return settings.client_min_version_android


def client_refusal(settings: Settings, path: str, headers: Headers) -> ErrorCode | None:
    """Why an API request from this client is refused, or None to serve it."""
    if path in EXEMPT_PATHS:
        return None
    version = headers.get("x-client-version")
    platform = headers.get("x-client-platform", "").lower()
    if version is None or not platform:
        if settings.app_environment in _UNVERSIONED_ALLOWED:
            return None
        return ErrorCode.CLIENT_UPGRADE_REQUIRED
    parsed = parse_version(version)
    if parsed is None or platform not in set(ClientPlatform):
        return ErrorCode.MALFORMED_REQUEST
    minimum = _minimum(settings, ClientPlatform(platform))
    if minimum is not None and parsed < (parse_version(minimum) or (0, 0, 0)):
        return ErrorCode.CLIENT_UPGRADE_REQUIRED
    return None
