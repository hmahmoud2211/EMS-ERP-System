"""Health endpoints (API_CONVENTIONS §19), against the real PostgreSQL, Redis, and MinIO."""

from app.core.config import Environment, Settings
from app.core.resources import AppResources
from app.integrations.object_storage import ObjectStorage
from app.main import build_registry, create_app
from tests.support.http import running_client


async def test_liveness_needs_no_dependencies(settings: Settings) -> None:
    async with running_client(create_app(settings, configure_logging=False)) as client:
        response = await client.get("/health/live")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


async def test_readiness_checks_every_dependency(
    settings: Settings, storage: ObjectStorage
) -> None:
    async with running_client(create_app(settings, configure_logging=False)) as client:
        response = await client.get("/health/ready")
    assert response.status_code == 200
    checks = {"database": "ok", "redis": "ok", "storage": "ok"}
    assert response.json() == {"status": "ok", "checks": checks}


async def failing_check(_: AppResources) -> None:
    raise ConnectionError("synthetic outage")


async def test_readiness_is_503_when_a_dependency_fails(
    settings: Settings, storage: ObjectStorage
) -> None:
    registry = build_registry(module_ids=())
    registry.add_readiness_check("probe", failing_check)
    app = create_app(settings, registry, configure_logging=False)
    async with running_client(app) as client:
        response = await client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "checks": {"database": "ok", "redis": "ok", "storage": "ok", "probe": "unavailable"},
    }


async def test_readiness_is_503_without_the_bucket(settings: Settings) -> None:
    missing = settings.model_copy(update={"storage_bucket": "ems-erp-no-such-bucket"})
    async with running_client(create_app(missing, configure_logging=False)) as client:
        response = await client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["checks"]["storage"] == "unavailable"


async def test_production_readiness_reveals_only_the_status(settings: Settings) -> None:
    production = settings.model_copy(update={"app_environment": Environment.PRODUCTION})
    registry = build_registry(module_ids=())
    registry.add_readiness_check("probe", failing_check)
    async with running_client(create_app(production, registry, configure_logging=False)) as client:
        response = await client.get("/health/ready")
        docs = await client.get("/api/v1/openapi.json")
    assert (response.status_code, response.json()) == (503, {"status": "unavailable"})
    assert docs.status_code == 404
