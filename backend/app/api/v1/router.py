"""Mounts every registered module router under /api/v1 (API_CONVENTIONS §1)."""

from fastapi import APIRouter

from app.core.exceptions import error_responses
from app.shared.registries import ModuleRegistry


def build_api_router(registry: ModuleRegistry) -> APIRouter:
    router = APIRouter(prefix="/api/v1", responses=error_responses(400, 401, 403, 404, 422, 500))
    for module_router in registry.routers:
        router.include_router(module_router)
    return router
