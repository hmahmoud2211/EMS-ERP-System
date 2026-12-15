"""Runs an app with its lifespan and returns an HTTP client bound to it.

Each client gets its own synthetic peer address, so per-IP rate limits, which live in the shared
Redis, never carry over from one test to another.
"""

import itertools
import secrets
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

import httpx
from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db_session
from app.core.permissions import public_access
from app.main import build_registry, create_app
from app.modules import INSTALLED_MODULES
from app.shared.registries import ModuleRegistry
from tests.support.access import GrantTable, header_authenticator, install

# Test routers declare their access rule like any module router (API_CONVENTIONS §17).
PUBLIC = [Depends(public_access)]

# Addresses from the benchmarking range 198.18.0.0/15 (RFC 2544), one per client. The start is
# random, so a quick rerun of the suite doesn't meet the limits counted by the previous run.
_PEER_COUNT = 125_000
_PEERS = (
    f"198.{18 + n // 62_500}.{n // 250 % 250}.{n % 250 + 1}"
    for n in (i % _PEER_COUNT for i in itertools.count(secrets.randbelow(_PEER_COUNT)))
)


def next_peer() -> str:
    return next(_PEERS)


def app_with_routers(settings: Settings, *routers: APIRouter) -> FastAPI:
    """The real app factory, with no business modules and the given test routers under /api/v1."""
    registry = build_registry(module_ids=())
    for router in routers:
        registry.add_router(router)
    return create_app(settings, registry, configure_logging=False)


@asynccontextmanager
async def running_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, client=(next_peer(), 50000))
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client


def app_of(client: httpx.AsyncClient) -> FastAPI:
    """The app a test client calls, for what HTTP can't reach: its registry, or its socket."""
    transport = client._transport
    assert isinstance(transport, httpx.ASGITransport)
    return cast(FastAPI, transport.app)


def _use_session(app: FastAPI, session: AsyncSession) -> None:
    async def use_test_session() -> AsyncIterator[AsyncSession]:
        try:
            yield session
        finally:
            await session.rollback()

    app.dependency_overrides[get_db_session] = use_test_session


@asynccontextmanager
async def signed_in_client(
    settings: Settings,
    session: AsyncSession,
    grants: GrantTable,
    extend: Callable[[ModuleRegistry], None] | None = None,
) -> AsyncIterator[httpx.AsyncClient]:
    """The real app with every installed module and real sign-in (`auth`), on the test's session.

    Permissions come from the grant table, which replaces the `access` resolver, so a test grants
    exactly what it needs. `access_client` keeps the real resolver. `extend` adds test-only
    registrations, as for `module_client`.
    """
    registry = build_registry()
    registry.permission_resolver = grants.resolve  # In place of the `access` resolver.
    if extend is not None:
        extend(registry)
    app = create_app(settings, registry, configure_logging=False)
    _use_session(app, session)
    async with running_client(app) as client:
        yield client


@asynccontextmanager
async def access_client(
    settings: Settings,
    session: AsyncSession,
    extend: Callable[[ModuleRegistry], None] | None = None,
) -> AsyncIterator[httpx.AsyncClient]:
    """The app with the real `access` resolver: grants come from role assignments and templates in
    the database. Every module but `auth` is installed; callers use the test header (`Caller`).
    `extend` adds test-only registrations, as for `module_client`."""
    registry = build_registry(tuple(m for m in INSTALLED_MODULES if m != "auth"))
    registry.set_authenticator(header_authenticator)
    if extend is not None:
        extend(registry)
    app = create_app(settings, registry, configure_logging=False)
    _use_session(app, session)
    async with running_client(app) as client:
        yield client


@asynccontextmanager
async def module_client(
    settings: Settings,
    session: AsyncSession,
    grants: GrantTable,
    *module_ids: str,
    extend: Callable[[ModuleRegistry], None] | None = None,
) -> AsyncIterator[httpx.AsyncClient]:
    """The real app with only `module_ids` installed, on the test's rolled-back session.

    Authentication and grants come from the test doubles (`tests/support/access.py`). Like the real
    session dependency, whatever a request didn't commit is rolled back, so keep ids rather than
    ORM objects across requests. `extend` adds test-only registrations, such as a document type.
    """
    registry = install(build_registry(module_ids), grants)
    if extend is not None:
        extend(registry)
    app = create_app(settings, registry, configure_logging=False)
    _use_session(app, session)
    async with running_client(app) as client:
        yield client
