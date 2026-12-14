"""Runs an app with its lifespan and returns an HTTP client bound to it."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, Depends, FastAPI

from app.core.config import Settings
from app.core.permissions import public_access
from app.main import build_registry, create_app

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
