"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
`test_scopes.py` covers who sees which project.
"""

import uuid

import httpx
import pytest

from app.modules.projects.permissions import BUDGETS_VIEW, TASKS_MANAGE, VIEW
from app.modules.projects.routers import ROUTERS
from app.modules.projects.tests.endpoints import (
    ENDPOINTS,
    NEEDS_AN_APPROVAL,
    OF_BUDGETS,
    OF_PLAN,
    OF_PROJECTS,
    OF_WORK,
    ProjectEndpoint,
    ProjectRecords,
    placeholder_records,
    project_records,
)
from app.modules.projects.tests.support import ALL_PERMISSIONS, Delivery, works_on
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send

ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
ON_PROJECTS = [e for e in (*OF_PROJECTS, *OF_PLAN, *OF_WORK, *OF_BUDGETS) if e.kind == "record"]
CHANGES = [e for e in ON_PROJECTS if e.permission != VIEW] + [*OF_WORK]
PROTECTED = [e for e in ENDPOINTS if e.permission != MEMBER]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)


@pytest.fixture
async def records(delivery: Delivery) -> ProjectRecords:
    return await project_records(delivery, await delivery.person())


def _needed(endpoint: ProjectEndpoint) -> str:
    """What does it in the end: a route that is open to more people has rules of its own."""
    if endpoint in OF_WORK:
        return TASKS_MANAGE
    return BUDGETS_VIEW if endpoint.permission == MEMBER else endpoint.permission


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 52


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: ProjectEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: ProjectEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_permission_and_projects_view_are_enough(
    client: httpx.AsyncClient,
    delivery: Delivery,
    records: ProjectRecords,
    endpoint: ProjectEndpoint,
) -> None:
    person = await delivery.person()
    caller = delivery.caller(person, *{VIEW, _needed(endpoint)}, "contracts.view")
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.path == NEEDS_AN_APPROVAL:
        assert error_code(response) == (409, "invalid_state_transition")
        return
    assert response.status_code in {200, 201, 204}, response.text


@pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    delivery: Delivery,
    records: ProjectRecords,
    endpoint: ProjectEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = delivery.caller(await delivery.person(), *others, "contracts.view")
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: Delivery,
    records: ProjectRecords,
    endpoint: ProjectEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, manager: Caller, elsewhere: Delivery, endpoint: ProjectEndpoint
) -> None:
    theirs = await project_records(elsewhere, await elsewhere.person())
    response = await send(client, endpoint, manager.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", [*ON_PROJECTS, OF_PROJECTS[0]], ids=endpoint_id)
async def test_a_project_the_caller_does_not_work_on_looks_missing(
    client: httpx.AsyncClient,
    delivery: Delivery,
    records: ProjectRecords,
    endpoint: ProjectEndpoint,
) -> None:
    person = await delivery.person()
    caller = delivery.caller(person, VIEW, _needed(endpoint), over=works_on(person))
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", CHANGES, ids=endpoint_id)
async def test_seeing_a_project_is_not_enough_to_change_it(
    client: httpx.AsyncClient,
    delivery: Delivery,
    records: ProjectRecords,
    endpoint: ProjectEndpoint,
) -> None:
    person = await delivery.person()
    delivery.caller(person, VIEW)
    caller = delivery.caller(person, _needed(endpoint), over=works_on(person))
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")
