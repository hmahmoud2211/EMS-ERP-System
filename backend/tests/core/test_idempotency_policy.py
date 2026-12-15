"""Which routes take an `Idempotency-Key`, as OpenAPI publishes it (API_CONVENTIONS §9, D-087).

A stored request leaves its hash, and a stored response its body, in `idempotency_keys` for a day.
Neither may come from a request or a response that carries credentials, so such a route must be
marked `unsupported`. This test finds them by their fields, in every installed module.
"""

import re
from collections.abc import Iterator
from typing import Any, Final

import pytest
from fastapi import APIRouter, Depends

from app.api.v1.router import build_api_router
from app.core.config import Settings
from app.core.idempotency import idempotency_unsupported, require_idempotency_key
from app.core.permissions import require_authenticated
from app.main import build_registry, create_app
from app.shared.registries import RegistryError

# A field whose value is a credential: `password`, `new_password`, `refresh_token`, `secret`, ...
# A signed URL is one too: whoever has it can use it.
CREDENTIAL_FIELD: Final = re.compile(
    r"(^|_)(password|secret|token|recovery_codes|otpauth_uri|credentials?|api_key|private_key|upload_url)$"
)
# Names that look like one but hold a flag about it.
NOT_CREDENTIALS: Final = frozenset({"must_change_password"})
# Authenticated routes that carry credentials. Public routes never take a key.
UNSUPPORTED: Final = {
    "users_create_user",
    "users_change_password",
    "users_start_totp_enrollment",
    "users_confirm_totp_enrollment",
    "users_replace_recovery_codes",
    "auth_confirm_identity",
    "notifications_register_device",
    "documents_start_upload",
}


@pytest.fixture(scope="module")
def schema(settings: Settings) -> dict[str, Any]:
    return create_app(settings, configure_logging=False).openapi()


def _operations(schema: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    for path in schema["paths"].values():
        yield from path.items()


def _field_names(schema: dict[str, Any], node: Any, seen: set[str]) -> Iterator[str]:
    """Every property name reachable from `node`, through references, arrays, and unions."""
    if isinstance(node, dict):
        reference = node.get("$ref")
        if isinstance(reference, str):
            name = reference.rpartition("/")[2]
            if name not in seen:
                seen.add(name)
                yield from _field_names(schema, schema["components"]["schemas"][name], seen)
            return
        yield from node.get("properties", {})
        for value in node.values():
            yield from _field_names(schema, value, seen)
    elif isinstance(node, list):
        for item in node:
            yield from _field_names(schema, item, seen)


def _carries_credentials(schema: dict[str, Any], operation: dict[str, Any]) -> bool:
    bodies = [operation.get("requestBody", {})]
    bodies += [answer for code, answer in operation["responses"].items() if code.startswith("2")]
    names = set(_field_names(schema, bodies, set())) - NOT_CREDENTIALS
    return any(CREDENTIAL_FIELD.search(name) for name in names)


def test_every_post_route_publishes_its_policy_and_no_other_route_does(
    schema: dict[str, Any],
) -> None:
    for method, operation in _operations(schema):
        if method == "post":
            assert operation["x-idempotency"] in {"required", "optional", "unsupported"}
        else:
            assert "x-idempotency" not in operation, operation["operationId"]


def test_public_routes_never_take_a_key(schema: dict[str, Any]) -> None:
    for method, operation in _operations(schema):
        if method == "post" and operation.get("x-access") == "public":
            assert operation["x-idempotency"] == "unsupported", operation["operationId"]


def test_routes_that_carry_credentials_never_store_a_key(schema: dict[str, Any]) -> None:
    for method, operation in _operations(schema):
        if method == "post" and _carries_credentials(schema, operation):
            assert operation["x-idempotency"] == "unsupported", operation["operationId"]


def test_the_authenticated_routes_without_keys_are_the_reviewed_ones(
    schema: dict[str, Any],
) -> None:
    unsupported = {
        operation["operationId"]
        for method, operation in _operations(schema)
        if method == "post"
        and operation.get("x-access") != "public"
        and operation["x-idempotency"] == "unsupported"
    }
    assert unsupported == UNSUPPORTED


def test_a_route_cannot_both_require_and_refuse_a_key() -> None:
    router = APIRouter(prefix="/probes")

    @router.post(
        "/both",
        name="probes_both",
        dependencies=[
            Depends(require_authenticated),
            Depends(require_idempotency_key),
            Depends(idempotency_unsupported),
        ],
    )
    async def both() -> None:
        return None

    registry = build_registry(module_ids=())
    registry.add_router(router)
    with pytest.raises(RegistryError, match="both require and refuse"):
        build_api_router(registry)
