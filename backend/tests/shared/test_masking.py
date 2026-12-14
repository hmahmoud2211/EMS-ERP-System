"""Field masking (SECURITY §5, PERMISSIONS §2): a restricted field needs its own permission."""

import uuid
from collections.abc import AsyncIterator
from typing import Annotated

import httpx
import pytest
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.config import Settings
from app.core.permissions import AccessContext, PermissionDefinition, require_permission
from app.main import build_registry, create_app
from app.shared.services.masking import FieldMask, without
from tests.support.access import Caller, GrantTable, caller_with, install
from tests.support.http import running_client

VIEW = "probes.staff.view"
SALARY = "probes.salary.view"
BANK = "probes.bank.view"


class StaffRead(BaseModel):
    name: str
    salary: str | None
    bank_account: str | None


MASK = FieldMask({"salary": SALARY, "bank_account": BANK})
router = APIRouter(prefix="/probes", tags=["probes"])


@router.get("/staff", name="probes_get_staff", response_model_exclude_unset=True)
async def get_staff(
    access: Annotated[AccessContext, Depends(require_permission(VIEW))],
) -> StaffRead:
    record = StaffRead(name="Synthetic Person", salary="1000.00", bank_account=None)
    return await MASK.apply(record, access)


@pytest.fixture
def grants() -> GrantTable:
    return GrantTable()


@pytest.fixture
async def client(settings: Settings, grants: GrantTable) -> AsyncIterator[httpx.AsyncClient]:
    registry = build_registry(module_ids=())
    registry.add_permissions("probes", *(PermissionDefinition(c) for c in (VIEW, SALARY, BANK)))
    registry.add_router(router)
    app = create_app(settings, install(registry, grants), configure_logging=False)
    async with running_client(app) as test_client:
        yield test_client


async def fetch(client: httpx.AsyncClient, caller: Caller) -> dict[str, object]:
    response = await client.get("/api/v1/probes/staff", headers=caller.headers)
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


async def test_restricted_fields_are_left_out_without_their_permission(
    client: httpx.AsyncClient, grants: GrantTable
) -> None:
    caller = caller_with(grants, uuid.uuid7(), VIEW)
    assert await fetch(client, caller) == {"name": "Synthetic Person"}


async def test_each_field_permission_reveals_its_field_only(
    client: httpx.AsyncClient, grants: GrantTable
) -> None:
    """A revealed field keeps its value, null included: only hidden ones are left out."""
    caller = caller_with(grants, uuid.uuid7(), VIEW, SALARY)
    assert await fetch(client, caller) == {"name": "Synthetic Person", "salary": "1000.00"}
    grants.grant(caller.user_id, caller.organization_id, BANK)
    assert await fetch(client, caller) == {
        "name": "Synthetic Person",
        "salary": "1000.00",
        "bank_account": None,
    }


async def test_a_field_permission_counts_only_in_its_organization(
    client: httpx.AsyncClient, grants: GrantTable
) -> None:
    caller = caller_with(grants, uuid.uuid7(), VIEW)
    grants.grant(caller.user_id, uuid.uuid7(), SALARY, BANK)
    assert await fetch(client, caller) == {"name": "Synthetic Person"}


def test_without_unsets_only_the_hidden_fields() -> None:
    record = StaffRead(name="Synthetic Person", salary="1", bank_account="X")
    masked = without(record, {"salary"})
    assert masked.model_dump(exclude_unset=True) == {
        "name": "Synthetic Person",
        "bank_account": "X",
    }
    assert without(record, set()) is record
