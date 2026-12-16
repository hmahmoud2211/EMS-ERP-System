"""The authorization contract: fail-closed defaults, access rules, startup checks (§6.1, §17)."""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
import pytest
from fastapi import APIRouter, Depends, WebSocket

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import (
    AccessContext,
    Grant,
    PermissionDefinition,
    public_access,
    require_authenticated,
    require_permission,
)
from app.core.security import Principal
from app.main import build_registry, create_app
from app.shared.registries import ModuleRegistry, RegistryError
from app.shared.services.scope import DataScope
from tests.support.access import (
    TEST_USER_HEADER,
    Caller,
    GrantTable,
    header_authenticator,
    install,
)
from tests.support.http import running_client

PERMISSION = "probes.items.view"
router = APIRouter(prefix="/probes", tags=["probes"])


@router.get("/scoped", name="probes_get_scoped")
async def get_scoped(
    access: Annotated[AccessContext, Depends(require_permission(PERMISSION))],
) -> dict[str, str]:
    return {"organization_id": str(access.organization_id), "scope": access.grant.scope}


@router.get("/me", name="probes_get_me")
async def get_me(principal: Annotated[Principal, Depends(require_authenticated)]) -> dict[str, str]:
    return {"user_id": str(principal.user_id)}


@router.get("/open", name="probes_get_open", dependencies=[Depends(public_access)])
async def get_open() -> dict[str, bool]:
    return {"ok": True}


def _registry(*, authenticated: bool, grants: GrantTable | None = None) -> ModuleRegistry:
    registry = build_registry(module_ids=())
    registry.add_permissions("probes", PermissionDefinition(PERMISSION))
    registry.add_router(router)
    if authenticated:
        install(registry, grants or GrantTable())
    return registry


@pytest.fixture
def caller() -> Caller:
    return Caller(uuid.uuid7(), uuid.uuid7())


@asynccontextmanager
async def _client(settings: Settings, registry: ModuleRegistry) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(create_app(settings, registry, configure_logging=False)) as client:
        yield client


async def test_without_an_authenticator_every_protected_route_is_401(
    settings: Settings, caller: Caller
) -> None:
    async with _client(settings, _registry(authenticated=False)) as client:
        for path in ("/api/v1/probes/scoped", "/api/v1/probes/me"):
            response = await client.get(path, headers=caller.headers)
            assert response.status_code == 401
            assert response.json()["error"]["code"] == "authentication_required"
            assert response.headers["www-authenticate"] == "Bearer"
        assert (await client.get("/api/v1/probes/open")).status_code == 200


async def test_without_a_resolver_every_permission_check_is_denied(
    settings: Settings, caller: Caller
) -> None:
    registry = _registry(authenticated=False)
    registry.set_authenticator(header_authenticator)
    async with _client(settings, registry) as client:
        response = await client.get("/api/v1/probes/scoped", headers=caller.headers)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "permission_denied"
        me = await client.get("/api/v1/probes/me", headers=caller.headers)
        assert me.json() == {"user_id": str(caller.user_id)}


async def test_a_grant_admits_the_caller_with_its_scope(settings: Settings, caller: Caller) -> None:
    grants = GrantTable()
    grants.grant(caller.user_id, caller.organization_id, PERMISSION, scope=DataScope.BRANCH)
    async with _client(settings, _registry(authenticated=True, grants=grants)) as client:
        response = await client.get("/api/v1/probes/scoped", headers=caller.headers)
        assert response.status_code == 200
        assert response.json() == {
            "organization_id": str(caller.organization_id),
            "scope": "branch",
        }


async def test_a_grant_in_another_organization_does_not_count(
    settings: Settings, caller: Caller
) -> None:
    grants = GrantTable()
    grants.grant(caller.user_id, uuid.uuid7(), PERMISSION)
    async with _client(settings, _registry(authenticated=True, grants=grants)) as client:
        response = await client.get("/api/v1/probes/scoped", headers=caller.headers)
        assert response.status_code == 403


async def test_a_request_acts_under_another_permission_only_with_its_grant() -> None:
    """The scope is that grant's own, however wide the one that admitted the request is."""
    other = Grant("probes.others.view", DataScope.BRANCH)

    async def lookup(permission: str) -> Grant | None:
        return other if permission == other.permission else None

    organization_id = uuid.uuid7()
    admitted = AccessContext(
        Principal(uuid.uuid7()), organization_id, Grant(PERMISSION, DataScope.ALL), lookup
    )
    acting = await admitted.acting_under(other.permission)
    assert (acting.organization_id, acting.principal) == (organization_id, admitted.principal)
    assert acting.scope.data_scope is DataScope.BRANCH
    assert await acting.acting_under(other.permission) == acting
    with pytest.raises(AppError) as refused:
        await admitted.acting_under("probes.secrets.view")
    assert refused.value.code == "permission_denied"


async def test_the_organization_header_is_required_and_validated(
    settings: Settings, caller: Caller
) -> None:
    user = {TEST_USER_HEADER: str(caller.user_id)}
    async with _client(settings, _registry(authenticated=True)) as client:
        missing = await client.get("/api/v1/probes/scoped", headers=user)
        assert missing.status_code == 400
        assert missing.json()["error"]["code"] == "organization_context_required"
        invalid = await client.get(
            "/api/v1/probes/scoped", headers=user | {"X-Organization-ID": "not-a-uuid"}
        )
        assert invalid.status_code == 400
        assert invalid.json()["error"]["code"] == "malformed_request"


def test_openapi_publishes_each_route_access_rule(settings: Settings) -> None:
    app = create_app(settings, _registry(authenticated=False), configure_logging=False)
    paths = app.openapi()["paths"]
    assert paths["/api/v1/probes/scoped"]["get"]["x-permissions"] == [PERMISSION]
    assert paths["/api/v1/probes/me"]["get"]["x-access"] == "authenticated"
    assert paths["/api/v1/probes/open"]["get"]["x-access"] == "public"
    headers = [p["name"] for p in paths["/api/v1/probes/scoped"]["get"]["parameters"]]
    assert headers == ["X-Organization-ID"]


def test_a_route_without_an_access_rule_stops_the_app(settings: Settings) -> None:
    bare = APIRouter(prefix="/bare")
    bare.add_api_route("", get_open, name="bare_get_bare")
    registry = build_registry(module_ids=())
    registry.add_router(bare)
    with pytest.raises(RegistryError, match="exactly one access rule"):
        create_app(settings, registry, configure_logging=False)


def test_a_route_with_two_access_rules_stops_the_app(settings: Settings) -> None:
    doubled = APIRouter(prefix="/doubled", dependencies=[Depends(public_access)])
    doubled.add_api_route("", get_me, name="doubled_get_me")
    registry = build_registry(module_ids=())
    registry.add_router(doubled)
    with pytest.raises(RegistryError, match="found 2"):
        create_app(settings, registry, configure_logging=False)


def test_an_unregistered_permission_stops_the_app(settings: Settings) -> None:
    registry = build_registry(module_ids=())
    registry.add_router(router)
    with pytest.raises(RegistryError, match="unregistered permission"):
        create_app(settings, registry, configure_logging=False)


def test_a_nested_router_is_rejected(settings: Settings) -> None:
    outer = APIRouter(prefix="/outer")
    outer.include_router(router)
    registry = build_registry(module_ids=())
    registry.add_router(outer)
    with pytest.raises(RegistryError, match="separately"):
        create_app(settings, registry, configure_logging=False)


def test_permission_codes_are_validated_and_namespaced() -> None:
    with pytest.raises(ValueError, match="module"):
        PermissionDefinition("Probes.View")
    registry = ModuleRegistry()
    with pytest.raises(RegistryError, match="outside module"):
        registry.add_permissions("other", PermissionDefinition(PERMISSION))
    registry.add_permissions("probes", PermissionDefinition(PERMISSION))
    with pytest.raises(RegistryError, match="already registered"):
        registry.add_permissions("probes", PermissionDefinition(PERMISSION))


def test_the_authenticator_and_resolver_can_be_set_once() -> None:
    registry = install(ModuleRegistry(), GrantTable())
    with pytest.raises(RegistryError):
        install(registry, GrantTable())


def test_a_websocket_route_is_exempt_because_it_authenticates_itself(settings: Settings) -> None:
    sockets = APIRouter()

    @sockets.websocket("/probe-socket", name="probes_socket")
    async def socket(websocket: WebSocket) -> None:
        await websocket.close()

    registry = build_registry(module_ids=())
    registry.add_router(sockets)
    create_app(settings, registry, configure_logging=False)
