"""The app-version check, `426 client_upgrade_required` (API_CONVENTIONS §1, SECURITY §19)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
import pytest
from fastapi import APIRouter, Depends
from starlette.datastructures import Headers

from app.core.client_version import client_refusal, parse_version
from app.core.config import Environment, Settings
from app.core.exceptions import ErrorCode
from app.core.permissions import public_access
from tests.support.api import error_code
from tests.support.http import app_with_routers, running_client

router = APIRouter(prefix="/versioned", tags=["versioned"])


@router.get("", name="versioned_get", dependencies=[Depends(public_access)])
async def get_versioned() -> dict[str, bool]:
    return {"ok": True}


PATH = "/api/v1/versioned"
CURRENT = {"X-Client-Version": "2.4.0", "X-Client-Platform": "ios"}


def _settings(settings: Settings, environment: Environment = Environment.TEST) -> Settings:
    return settings.model_copy(
        update={
            "app_environment": environment,
            "client_min_version_ios": "2.4.0",
            "client_min_version_android": "2.3.1",
        }
    )


@asynccontextmanager
async def _client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(app_with_routers(settings, router)) as client:
        yield client


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1.2.3", (1, 2, 3)),
        ("10.0.12", (10, 0, 12)),
        ("2.4.0-beta.1", (2, 4, 0)),
        ("2.4.0+build.7", (2, 4, 0)),
        ("2.4", None),
        ("v2.4.0", None),
        ("2.4.0.1", None),
        ("", None),
        ("2.4.0-", None),
        ("1234567.0.0", None),
    ],
)
def test_parse_version(value: str, expected: tuple[int, int, int] | None) -> None:
    assert parse_version(value) == expected


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        (CURRENT, None),
        ({"X-Client-Version": "2.10.0", "X-Client-Platform": "ios"}, None),
        ({"X-Client-Version": "2.3.9", "X-Client-Platform": "ios"}, "client_upgrade_required"),
        ({"X-Client-Version": "2.4.0-rc.1", "X-Client-Platform": "iOS"}, None),
        ({"X-Client-Version": "2.3.1", "X-Client-Platform": "android"}, None),
        ({"X-Client-Version": "2.3.0", "X-Client-Platform": "ANDROID"}, "client_upgrade_required"),
        ({"X-Client-Version": "latest", "X-Client-Platform": "ios"}, "malformed_request"),
        ({"X-Client-Version": "2.4.0", "X-Client-Platform": "windows"}, "malformed_request"),
    ],
)
def test_the_minimum_applies_per_platform(
    settings: Settings, headers: dict[str, str], expected: str | None
) -> None:
    refusal = client_refusal(_settings(settings), PATH, Headers(headers))
    assert refusal == (ErrorCode(expected) if expected else None)


def test_without_a_minimum_every_well_formed_version_is_served(settings: Settings) -> None:
    old = Headers({"X-Client-Version": "0.0.1", "X-Client-Platform": "android"})
    assert client_refusal(settings, PATH, old) is None


@pytest.mark.parametrize(
    ("environment", "expected"),
    [
        (Environment.DEVELOPMENT, None),
        (Environment.TEST, None),
        (Environment.STAGING, ErrorCode.CLIENT_UPGRADE_REQUIRED),
        (Environment.PRODUCTION, ErrorCode.CLIENT_UPGRADE_REQUIRED),
    ],
)
@pytest.mark.parametrize(
    "headers",
    [{}, {"X-Client-Version": "2.4.0"}, {"X-Client-Platform": "ios"}],
)
def test_unversioned_clients_are_served_in_development_and_tests_only(
    settings: Settings,
    environment: Environment,
    expected: ErrorCode | None,
    headers: dict[str, str],
) -> None:
    configured = _settings(settings, environment)
    assert client_refusal(configured, PATH, Headers(headers)) == expected


@pytest.mark.parametrize("path", ["/api/v1/docs", "/api/v1/openapi.json"])
def test_the_api_documentation_is_exempt(settings: Settings, path: str) -> None:
    configured = _settings(settings, Environment.PRODUCTION)
    assert client_refusal(configured, path, Headers({})) is None


async def test_an_outdated_app_gets_426_in_the_error_envelope(settings: Settings) -> None:
    async with _client(_settings(settings)) as client:
        assert (await client.get(PATH, headers=CURRENT)).status_code == 200
        outdated = {"X-Client-Version": "2.3.9", "X-Client-Platform": "ios"}
        response = await client.get(PATH, headers=outdated)
        assert error_code(response) == (426, "client_upgrade_required")
        assert response.json()["error"]["request_id"] == response.headers["x-request-id"]
        malformed = {"X-Client-Version": "2", "X-Client-Platform": "ios"}
        assert error_code(await client.get(PATH, headers=malformed)) == (400, "malformed_request")


async def test_only_api_paths_are_checked(settings: Settings) -> None:
    async with _client(_settings(settings, Environment.STAGING)) as client:
        assert error_code(await client.get(PATH)) == (426, "client_upgrade_required")
        assert (await client.get("/health/live")).status_code == 200
