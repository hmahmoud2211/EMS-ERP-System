"""`require_membership`: a member's own records in a module, with no permission (D-091)."""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends, Request
from sqlalchemy import Select, Uuid, cast, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.permissions import Member, require_membership
from app.core.resources import AppResources
from app.core.security import Principal
from app.main import build_registry, create_app
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration, FeatureFlagDefinition
from tests.support.access import TEST_USER_HEADER, Caller, header_authenticator
from tests.support.api import error_code
from tests.support.http import running_client

router = APIRouter(prefix="/own-probes", tags=["probes"])
PROBES = "/api/v1/own-probes"


@router.get("", name="probes_get_own")
async def get_own(member: Annotated[Member, Depends(require_membership("probes"))]) -> Any:
    return {"user": member.principal.user_id, "organization": member.organization_id}


def _registry(member: Caller, *, module_on: bool = True, must_change: bool = False) -> Any:
    """`member` belongs to their organization, through a synthetic membership query."""
    registry = build_registry(module_ids=())
    registry.add_router(router)
    registry.add_feature_flags("probes", FeatureFlagDefinition("module.probes", default=module_on))

    def membership() -> Select[Any, Any]:
        return select(
            cast(literal(member.user_id), Uuid).label("user_id"),
            cast(literal(member.organization_id), Uuid).label("organization_id"),
        )

    async def authenticate(request: Request, session: AsyncSession) -> Principal | None:
        principal = await header_authenticator(request, session)
        if principal is None:
            return None
        return replace(principal, password_change_required=must_change)

    async def reader(
        _: AsyncSession, __: AppResources | None, ___: uuid.UUID | None
    ) -> Configuration:
        return Configuration({"module.probes": module_on}, frozenset())

    registry.membership_queries.append(membership)
    registry.set_configuration_reader(reader)
    registry.set_authenticator(authenticate)
    return registry


@asynccontextmanager
async def _client(settings: Settings, registry: ModuleRegistry) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(create_app(settings, registry, configure_logging=False)) as client:
        yield client


async def test_a_member_is_admitted_in_their_organization_only(settings: Settings) -> None:
    member = Caller(uuid.uuid7(), uuid.uuid7())
    elsewhere = Caller(member.user_id, uuid.uuid7())
    stranger = Caller(uuid.uuid7(), member.organization_id)
    async with _client(settings, _registry(member)) as client:
        admitted = await client.get(PROBES, headers=member.headers)
        assert admitted.json() == {
            "user": str(member.user_id),
            "organization": str(member.organization_id),
        }
        for caller in (elsewhere, stranger):
            refused = await client.get(PROBES, headers=caller.headers)
            assert error_code(refused) == (403, "permission_denied")


async def test_signing_in_and_an_organization_are_needed(settings: Settings) -> None:
    member = Caller(uuid.uuid7(), uuid.uuid7())
    async with _client(settings, _registry(member)) as client:
        organization = {"X-Organization-ID": str(member.organization_id)}
        anonymous = await client.get(PROBES, headers=organization)
        assert error_code(anonymous) == (401, "authentication_required")
        nowhere = await client.get(PROBES, headers={TEST_USER_HEADER: str(member.user_id)})
        assert error_code(nowhere) == (400, "organization_context_required")


async def test_a_switched_off_module_refuses_its_members_and_says_nothing_to_others(
    settings: Settings,
) -> None:
    member = Caller(uuid.uuid7(), uuid.uuid7())
    stranger = Caller(uuid.uuid7(), member.organization_id)
    async with _client(settings, _registry(member, module_on=False)) as client:
        refused = await client.get(PROBES, headers=member.headers)
        assert error_code(refused) == (403, "module_disabled")
        denied = await client.get(PROBES, headers=stranger.headers)
        assert error_code(denied) == (403, "permission_denied")


async def test_a_required_password_change_comes_first(settings: Settings) -> None:
    member = Caller(uuid.uuid7(), uuid.uuid7())
    async with _client(settings, _registry(member, must_change=True)) as client:
        refused = await client.get(PROBES, headers=member.headers)
        assert error_code(refused) == (403, "password_change_required")


def test_openapi_publishes_the_rule_and_its_module(settings: Settings) -> None:
    member = Caller(uuid.uuid7(), uuid.uuid7())
    app = create_app(settings, _registry(member), configure_logging=False)
    operation = app.openapi()["paths"][PROBES]["get"]
    assert (operation["x-access"], operation["x-module"]) == ("member", "probes")
