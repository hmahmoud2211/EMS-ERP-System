"""Runs an app with its lifespan and returns an HTTP client bound to it."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import get_db_session
from app.core.permissions import public_access
from app.main import build_registry, create_app
from tests.support.access import GrantTable, install

# Test routers declare their access rule like any module router (API_CONVENTIONS §17).
PUBLIC = [Depends(public_access)]


def app_with_routers(settings: Settings, *routers: APIRouter) -> FastAPI:
    """The real app factory, with no business modules and the given test routers under /api/v1."""
    registry = build_registry(module_ids=())
    for router in routers:
        registry.add_router(router)
    return create_app(settings, registry, configure_logging=False)


@asynccontextmanager
async def running_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client


@asynccontextmanager
async def module_client(
    settings: Settings, session: AsyncSession, grants: GrantTable, *module_ids: str
) -> AsyncIterator[httpx.AsyncClient]:
    """The real app with only `module_ids` installed, on the test's rolled-back session.

    Authentication and grants come from the test doubles (`tests/support/access.py`). Like the real
    session dependency, whatever a request didn't commit is rolled back, so keep ids rather than
    ORM objects across requests.
    """
    registry = install(build_registry(module_ids), grants)
    app = create_app(settings, registry, configure_logging=False)

    async def use_test_session() -> AsyncIterator[AsyncSession]:
        try:
            yield session
        finally:
            await session.rollback()

    app.dependency_overrides[get_db_session] = use_test_session
    async with running_client(app) as client:
        yield client
