"""Application factory. Run with: uvicorn app.main:create_app --factory"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.routing import APIRoute

from app import __version__
from app.api.health import router as health_router
from app.api.v1.router import build_api_router
from app.core.body_limit import BodySizeLimitMiddleware
from app.core.config import Settings, get_settings
from app.core.database import check_database
from app.core.error_handlers import register_exception_handlers
from app.core.idempotency_middleware import IdempotencyMiddleware
from app.core.logging import setup_logging
from app.core.middleware import RequestContextMiddleware
from app.core.modules import register_modules
from app.core.redis import check_redis
from app.core.resources import AppResources, open_resources
from app.modules import INSTALLED_MODULES
from app.shared.registries import ModuleRegistry
from app.shared.services.idempotency import IdempotentReplay, replay_response


def _operation_id(route: APIRoute) -> str:
    """operationId is the route name, `<module>_<verb>_<resource>` (API_CONVENTIONS §16)."""
    return route.name


async def _replay(_: Request, exc: Exception) -> Response:
    assert isinstance(exc, IdempotentReplay)  # noqa: S101  # Registered for IdempotentReplay only.
    return replay_response(exc)


async def _check_database(resources: AppResources) -> None:
    await check_database(resources.engine)


async def _check_redis(resources: AppResources) -> None:
    await check_redis(resources.redis)


async def _check_storage(resources: AppResources) -> None:
    await resources.storage.check()


def build_registry(module_ids: tuple[str, ...] = INSTALLED_MODULES) -> ModuleRegistry:
    registry = ModuleRegistry()
    registry.add_readiness_check("database", _check_database)
    registry.add_readiness_check("redis", _check_redis)
    registry.add_readiness_check("storage", _check_storage)
    register_modules(registry, module_ids)
    return registry


def create_app(
    settings: Settings | None = None,
    registry: ModuleRegistry | None = None,
    *,
    configure_logging: bool = True,
) -> FastAPI:
    settings = settings or get_settings()
    registry = registry or build_registry()
    if configure_logging:
        setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        resources = open_resources(settings)
        app.state.resources = resources
        try:
            yield
        finally:
            await resources.close()

    docs_enabled = settings.api_docs_enabled
    app = FastAPI(
        title="EMS ERP API",
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/v1/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json" if docs_enabled else None,
        swagger_ui_oauth2_redirect_url=None,
        generate_unique_id_function=_operation_id,
    )
    app.state.settings = settings
    app.state.registry = registry
    register_exception_handlers(app)
    app.add_exception_handler(IdempotentReplay, _replay)
    # The last one added runs first: the request context wraps the size limit's responses too, and
    # a keyed request's transaction (D-087) opens only for a body within the limit.
    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.request_body_max_bytes)
    app.add_middleware(RequestContextMiddleware)
    app.include_router(health_router)
    app.include_router(build_api_router(registry))
    return app
