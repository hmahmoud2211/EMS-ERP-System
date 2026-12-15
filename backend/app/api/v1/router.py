"""Mounts every registered module router under /api/v1 (API_CONVENTIONS §1, §17).

Each route must declare exactly one access rule (app.core.permissions), and every permission it
names must be registered. A route that breaks either rule stops the app at startup, so no endpoint
can ship without an authorization decision. The rule is also published in OpenAPI as
`x-permissions` or `x-access`, a step-up requirement as `x-step-up`, and each POST route's
`Idempotency-Key` policy as `x-idempotency` (API_CONVENTIONS §9, D-087).

A WebSocket route is the exception: it authenticates with the socket's first message, never with
a header or the URL, and closes the socket itself (API_CONVENTIONS §14, D-033, D-091).
"""

from collections.abc import Iterator

from fastapi import APIRouter
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, APIWebSocketRoute

from app.core.exceptions import error_responses
from app.core.idempotency import (
    API_V1_PREFIX,
    OPENAPI_EXTENSION,
    IdempotencyPolicy,
    IdempotencyUnsupported,
    RequireIdempotencyKey,
)
from app.core.permissions import (
    AccessRule,
    PublicAccess,
    RequirePermission,
    RequireRecentAuthentication,
)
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
    calls = list(_calls(route.dependant))
    if any(isinstance(call, RequireRecentAuthentication) for call in calls):
        extension["x-step-up"] = True
    if "POST" in (route.methods or ()):
        extension[OPENAPI_EXTENSION] = _idempotency_policy(rule, calls)
    route.openapi_extra = (route.openapi_extra or {}) | extension


def _idempotency_policy(rule: AccessRule, calls: list[object]) -> IdempotencyPolicy:
    """`required` or `unsupported` when the route says so; public routes never take a key."""
    required = any(isinstance(call, RequireIdempotencyKey) for call in calls)
    unsupported = isinstance(rule, PublicAccess) or any(
        isinstance(call, IdempotencyUnsupported) for call in calls
    )
    if required and unsupported:
        msg = "A route cannot both require and refuse an Idempotency-Key"
        raise RegistryError(msg)
    if required:
        return IdempotencyPolicy.REQUIRED
    return IdempotencyPolicy.UNSUPPORTED if unsupported else IdempotencyPolicy.OPTIONAL


def build_api_router(registry: ModuleRegistry) -> APIRouter:
    router = APIRouter(
        prefix=API_V1_PREFIX, responses=error_responses(400, 401, 403, 404, 422, 500)
    )
    for module_router in registry.routers:
        for route in module_router.routes:
            if isinstance(route, APIWebSocketRoute):
                continue
            if not isinstance(route, APIRoute):
                msg = "Register each module router separately; nested routers are not checked"
                raise RegistryError(msg)
            _declare_access(route, registry)
        router.include_router(module_router)
    return router
