"""`GET /me/bootstrap`: what the app builds its navigation from (MODULE_REGISTRY §1, D-074).

Permissions come from the role assignments and the employee template in the database, not the grant
table, exactly as the resolver reads them (`access/tests/test_effective.py`).
"""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.modules.auth.tests.api import sign_in
from app.modules.settings.models import ModuleSetting, OrganizationBranding, PasswordPolicy
from app.modules.settings.services.policies import record_values
from app.modules.users.interface import User
from app.modules.users.tests.factories import Account, passwords_for
from app.shared.services.account_policy import AccountPolicy
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, GrantTable, ensure_test_user
from tests.support.api import error_code
from tests.support.http import signed_in_client

BOOTSTRAP = "/api/v1/me/bootstrap"
INSTALLED = ["access", "employees", "organizations", "settings", "users"]
TEMPLATE = {"employees.directory.view": "organization", "organizations.view": "organization"}


def as_user(user_id: uuid.UUID, organization_id: uuid.UUID | None = None) -> dict[str, str]:
    headers = {TEST_USER_HEADER: str(user_id)}
    if organization_id is not None:
        headers["X-Organization-ID"] = str(organization_id)
    return headers


async def bootstrap(client: httpx.AsyncClient, headers: dict[str, str]) -> dict[str, Any]:
    response = await client.get(BOOTSTRAP, headers=headers)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def organization_ids(body: dict[str, Any]) -> list[uuid.UUID]:
    return [uuid.UUID(organization["id"]) for organization in body["organizations"]]


async def test_a_member_gets_its_organization_and_what_it_may_do_there(
    client: httpx.AsyncClient, org_a: AccessRecords
) -> None:
    body = await bootstrap(client, as_user(org_a.user_id))
    assert body["user"]["id"] == str(org_a.user_id)
    assert organization_ids(body) == [org_a.organization_id]
    assert body["active_organization_id"] == str(org_a.organization_id)
    assert body["permissions"] == {"users.view": "organization"}
    assert sorted(body["modules"]) == INSTALLED
    assert body["feature_flags"] == {"module.employees": True}
    assert body["branding"] == {
        "primary_color": None,
        "secondary_color": None,
        "logo_file_id": None,
    }
    assert body["password_change_required"] is False
    assert body["mfa_enrollment_required"] is False


async def test_an_employee_holds_the_employee_template(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
) -> None:
    user = await factories.users.create(db_session)
    await factories.employees.placed_in(db_session, org_a, user_id=user.id)
    user_id = user.id
    await db_session.commit()
    body = await bootstrap(client, as_user(user_id))
    assert body["permissions"] == TEMPLATE


async def test_another_organization_must_be_one_of_the_users(
    client: httpx.AsyncClient, org_a: AccessRecords, org_b: AccessRecords
) -> None:
    for organization_id in (org_b.organization_id, uuid.uuid7()):
        response = await client.get(BOOTSTRAP, headers=as_user(org_a.user_id, organization_id))
        assert error_code(response) == (403, "permission_denied")


async def test_a_member_of_two_organizations_chooses_the_active_one(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    await assign(db_session, org_a.user_id, org_b.role_id, org_b.organization_id)
    db_session.add(
        OrganizationBranding(organization_id=org_b.organization_id, primary_color="#0B5FFF")
    )
    await db_session.commit()
    body = await bootstrap(client, as_user(org_a.user_id, org_b.organization_id))
    assert set(organization_ids(body)) == {org_a.organization_id, org_b.organization_id}
    assert body["active_organization_id"] == str(org_b.organization_id)
    assert body["branding"] == {
        "primary_color": "#0B5FFF",
        "secondary_color": None,
        "logo_file_id": None,
    }


async def test_a_group_wide_grant_reaches_every_active_organization(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    role = await factories.roles.custom(db_session, None, {"users.view": DataScope.ALL})
    user = await factories.users.create(db_session)
    await assign(db_session, user.id, role.id, org_a.organization_id)
    user_id = user.id
    await db_session.commit()
    body = await bootstrap(client, as_user(user_id, org_b.organization_id))
    assert {org_a.organization_id, org_b.organization_id} <= set(organization_ids(body))
    assert body["permissions"] == {"users.view": "all"}


async def test_a_switched_off_module_and_its_permissions_are_left_out(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
) -> None:
    user = await factories.users.create(db_session)
    await factories.employees.placed_in(db_session, org_a, user_id=user.id)
    user_id = user.id
    off = ModuleSetting(organization_id=org_a.organization_id, module_id="employees", enabled=False)
    db_session.add(off)
    await db_session.commit()
    body = await bootstrap(client, as_user(user_id))
    assert "employees" not in body["modules"]
    assert body["permissions"] == {"organizations.view": "organization"}


async def test_nothing_is_permitted_until_mfa_is_on_where_it_is_required(
    client: httpx.AsyncClient, db_session: AsyncSession, org_a: AccessRecords
) -> None:
    rules = record_values(AccountPolicy(mfa_required=True))
    db_session.add(PasswordPolicy(organization_id=org_a.organization_id, **rules))
    await db_session.commit()
    body = await bootstrap(client, as_user(org_a.user_id))
    assert body["mfa_enrollment_required"] is True
    assert body["permissions"] == {}
    assert sorted(body["modules"]) == INSTALLED


async def test_an_account_without_an_organization_gets_no_permissions(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user_id = uuid.uuid7()
    await ensure_test_user(db_session, user_id)
    await db_session.commit()
    body = await bootstrap(client, as_user(user_id))
    assert body["organizations"] == []
    assert body["active_organization_id"] is None
    assert body["permissions"] == {}
    assert body["modules"] == []
    assert body["feature_flags"] == {"module.employees": True}


async def test_requires_authentication(client: httpx.AsyncClient) -> None:
    assert error_code(await client.get(BOOTSTRAP)) == (401, "authentication_required")


@pytest.fixture
async def signed_in(
    settings: Settings, db_session: AsyncSession
) -> AsyncIterator[httpx.AsyncClient]:
    async with signed_in_client(settings, db_session, GrantTable()) as test_client:
        yield test_client


async def test_nothing_is_permitted_while_a_password_change_is_required(
    signed_in: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    factories: AccessFactories,
    org_a: AccessRecords,
) -> None:
    """Real sign-in: the access token says a change is due (D-063)."""
    user = await factories.users.with_password(db_session, passwords_for(settings))
    await assign(db_session, user.id, org_a.role_id, org_a.organization_id)
    account = Account(user.id, user.email)
    forced = update(User).where(User.id == user.id).values(must_change_password=True)
    await db_session.execute(forced)
    await db_session.commit()

    tokens = await sign_in(signed_in, account)
    body = await bootstrap(signed_in, tokens.headers)
    assert body["password_change_required"] is True
    assert body["user"]["must_change_password"] is True
    assert body["permissions"] == {}
    assert organization_ids(body) == [org_a.organization_id]
