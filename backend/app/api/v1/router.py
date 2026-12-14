"""Mounts every registered module router under /api/v1 (API_CONVENTIONS §1, §17).

Each route must declare exactly one access rule (app.core.permissions), and every permission it
names must be registered. A route that breaks either rule stops the app at startup, so no endpoint
can ship without an authorization decision. The rule is also published in OpenAPI as
`x-permissions` or `x-access`, and a step-up requirement as `x-step-up`.
"""

from collections.abc import Iterator

from fastapi import APIRouter
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from app.core.exceptions import error_responses
from app.core.permissions import AccessRule, RequirePermission, RequireRecentAuthentication
from app.shared.registries import ModuleRegistry, RegistryError


def _calls(dependant: Dependant) -> Iterator[object]:
    for dependency in dependant.dependencies:
        yield dependency.call
        yield from _calls(dependency)


def access_rules(route: APIRoute) -> list[AccessRule]:
    """The access rules a route declares, directly or through its router's dependencies."""
    return [call for call in _calls(route.dependant) if isinstance(call, AccessRule)]


def _declare_access(route: APIRoute, registry: ModuleRegistry) -> None:
    rules = access_rules(route)
    if len(rules) != 1:
        msg = f"Route {route.name!r} must declare exactly one access rule, found {len(rules)}"
        raise RegistryError(msg)
    rule = rules[0]
    if isinstance(rule, RequirePermission) and rule.permission not in registry.permissions:
        msg = f"Route {route.name!r} requires unregistered permission {rule.permission!r}"
        raise RegistryError(msg)
    extension = rule.openapi_extension()
    if any(isinstance(call, RequireRecentAuthentication) for call in _calls(route.dependant)):
        extension["x-step-up"] = True
    route.openapi_extra = (route.openapi_extra or {}) | extension


def build_api_router(registry: ModuleRegistry) -> APIRouter:
    router = APIRouter(prefix="/api/v1", responses=error_responses(400, 401, 403, 404, 422, 500))
    for module_router in registry.routers:
        for route in module_router.routes:
            if not isinstance(route, APIRoute):
                msg = "Register each module router separately; nested routers are not checked"
                raise RegistryError(msg)
            _declare_access(route, registry)
        router.include_router(module_router)
    return router
