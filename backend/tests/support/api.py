"""Helpers for module API tests: the endpoint table, requests, and error assertions (D-057).

A module lists every endpoint in `tests/endpoints.py` as an `Endpoint`, with the permission it
needs and a valid request body. Its access-matrix tests run each endpoint without credentials,
without the permission, and against another organization. `declared_routes` lets a test check that
the table and the module's routes are the same, so a new endpoint can't skip the matrix.
"""

import re
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any, Final, Protocol

import httpx
from fastapi import APIRouter
from fastapi.routing import APIRoute

from app.api.v1.router import access_rules
from app.core.permissions import RequireMembership, RequirePermission

# In place of a permission, for a route any member of the organization may call.
MEMBER: Final = "member"


class Records(Protocol):
    """A module's test records, by resource name: `id_of("branch")`."""

    def id_of(self, resource: str) -> uuid.UUID: ...


@dataclass(frozen=True)
class Endpoint[RecordsT: Records]:
    method: str
    # The full path, with `{id}` for the record the endpoint acts on, and `{parent}` for the one it
    # belongs to.
    path: str
    permission: str
    resource: str
    body: Callable[[RecordsT], dict[str, Any]] | None = None
    parent: str | None = None  # The resource of `{parent}`.
    # The query string of an endpoint that requires one. It may name the record: `{id}`.
    query: str = ""
    # The route refuses a request without an `Idempotency-Key`.
    keyed: bool = False

    @property
    def kind(self) -> str:
        """`list`, `create`, or `record` (reads or acts on one existing record)."""
        if "{id}" in self.path + self.query:
            return "record"
        return "list" if self.method == "GET" else "create"

    @property
    def route(self) -> tuple[str, str]:
        """The endpoint's key in `declared_routes`."""
        return self.method, self.path.replace("{parent}", "{id}")

    @property
    def name(self) -> str:
        return f"{self.method} {self.path}"

    def url(self, records: RecordsT | None = None) -> str:
        """The path for `records`' record of this resource, or for a random id."""

        def id_of(resource: str | None) -> uuid.UUID:
            return records.id_of(resource) if records and resource else uuid.uuid7()

        url = f"{self.path}?{self.query}" if self.query else self.path
        return url.format(id=id_of(self.resource), parent=id_of(self.parent))

    def payload(self, records: RecordsT) -> dict[str, Any] | None:
        return self.body(records) if self.body is not None else None


def endpoint_id(endpoint: Endpoint[Any]) -> str:
    return endpoint.name


def declared_routes(routers: Iterable[APIRouter]) -> dict[tuple[str, str], str]:
    """`{(method, path with {id}): permission}` of every route of the routers, or `MEMBER`."""
    declared: dict[tuple[str, str], str] = {}
    for router in routers:
        for route in router.routes:
            assert isinstance(route, APIRoute)
            (rule,) = access_rules(route)
            assert isinstance(rule, RequirePermission | RequireMembership)
            path = "/api/v1" + re.sub(r"\{[a-z_]+\}", "{id}", route.path)
            for method in route.methods or ():
                declared[method, path] = (
                    rule.permission if isinstance(rule, RequirePermission) else MEMBER
                )
    return declared


async def send[RecordsT: Records](
    client: httpx.AsyncClient,
    endpoint: Endpoint[RecordsT],
    headers: dict[str, str],
    records: RecordsT,
) -> httpx.Response:
    """Calls `endpoint` on `records` with its valid request body."""
    if endpoint.keyed:
        headers = headers | {"Idempotency-Key": str(uuid.uuid7())}
    return await client.request(
        endpoint.method, endpoint.url(records), headers=headers, json=endpoint.payload(records)
    )


def error_code(response: httpx.Response) -> tuple[int, str]:
    """`(status, error code)` of an error envelope."""
    code: str = response.json()["error"]["code"]
    return response.status_code, code


def field_errors(response: httpx.Response) -> set[tuple[str, str]]:
    """`{(field, field code)}` of an error envelope's details."""
    details: list[dict[str, Any]] = response.json()["error"]["details"]
    return {(detail["field"], detail["code"]) for detail in details}
