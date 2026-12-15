"""Global search finds what each module's own list would show the caller, and nothing else."""

from functools import partial

import httpx
import pytest

from app.modules.approvals.tests.requests import numbered_request
from app.modules.calendar.tests.support import Agenda
from app.modules.documents.tests.support import Library, reach_of
from app.modules.employees.tests.factories import rename
from app.modules.search.tests.support import (
    CALENDAR_VIEW,
    DIRECTORY_VIEW,
    DOCUMENT,
    DOCUMENTS_VIEW,
    EMPLOYEE,
    EVENT,
    REQUEST,
    REQUESTS_CREATE,
    SEARCH,
    Switches,
    found,
)
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable
from tests.support.api import error_code

ANYONE = "synthetic"  # In the name of every synthetic person and document.


async def test_requires_signing_in(client: httpx.AsyncClient, library: Library) -> None:
    headers = {"X-Organization-ID": str(library.organization_id)}
    response = await client.get(SEARCH, params={"q": ANYONE}, headers=headers)
    assert error_code(response) == (401, "authentication_required")


async def test_requires_an_active_organization(client: httpx.AsyncClient, library: Library) -> None:
    headers = {TEST_USER_HEADER: str((await library.person()).user_id)}
    response = await client.get(SEARCH, params={"q": ANYONE}, headers=headers)
    assert error_code(response) == (400, "organization_context_required")


async def test_refuses_whoever_is_not_a_member(
    client: httpx.AsyncClient, library: Library, elsewhere: Library
) -> None:
    outsider = Caller((await elsewhere.person()).user_id, library.organization_id)
    response = await client.get(SEARCH, params={"q": ANYONE}, headers=outsider.headers)
    assert error_code(response) == (403, "permission_denied")


async def test_is_refused_while_switched_off(
    client: httpx.AsyncClient, library: Library, switches: Switches
) -> None:
    caller = library.caller(await library.person(), DIRECTORY_VIEW)
    switches.off[library.organization_id] = {"search"}
    response = await client.get(SEARCH, params={"q": ANYONE}, headers=caller.headers)
    assert error_code(response) == (403, "module_disabled")


async def test_a_member_without_permissions_finds_nothing(
    client: httpx.AsyncClient, library: Library
) -> None:
    """Not even the documents they own: the module's list is closed to them too."""
    person = await library.person()
    await library.document(person)
    assert await found(client, library.caller(person), ANYONE) == []


@pytest.mark.parametrize(
    ("permission", "entity_type"), [(DIRECTORY_VIEW, EMPLOYEE), (DOCUMENTS_VIEW, DOCUMENT)]
)
async def test_each_source_needs_its_own_permission(
    client: httpx.AsyncClient, library: Library, permission: str, entity_type: str
) -> None:
    person = await library.person()
    await rename(library.session, person.employee_id, full_name_en="Zeta Synthetic")
    document = await library.document(person, title="Zeta")
    expected = {EMPLOYEE: person.employee_id, DOCUMENT: document}[entity_type]
    caller = library.caller(person, permission)
    assert await found(client, caller, "zeta") == [expected]


async def test_managing_employees_is_not_the_directory(
    client: httpx.AsyncClient, library: Library
) -> None:
    caller = library.caller(await library.person(), "employees.view")
    assert await found(client, caller, ANYONE) == []


async def test_finds_nothing_of_another_organization(
    client: httpx.AsyncClient, library: Library, elsewhere: Library
) -> None:
    person, stranger = await library.person(), await elsewhere.person()
    for someone in (person, stranger):
        await rename(library.session, someone.employee_id, full_name_en="Zeta Synthetic")
    await elsewhere.document(stranger, title="Zeta")
    caller = library.caller(person, DIRECTORY_VIEW, DOCUMENTS_VIEW, REQUESTS_CREATE)
    assert await found(client, caller, "zeta") == [person.employee_id]


async def test_finds_only_the_documents_one_may_open(
    client: httpx.AsyncClient, library: Library, grants: GrantTable
) -> None:
    reader, near, far = [await library.person() for _ in range(3)]
    own = await library.document(reader, title="Zeta", confidentiality="restricted")
    covered = await library.document(near, title="Zeta")
    secret = await library.document(near, title="Zeta", confidentiality="confidential")
    folder = await library.folder(level="confidential")
    await library.document(near, title="Zeta", folder_id=folder)
    await library.document(far, title="Zeta")

    caller = library.caller(reader)
    allow = partial(
        grants.grant,
        reader.user_id,
        library.organization_id,
        scope=DataScope.DEPARTMENT,
        reach=reach_of(near),
    )
    allow(DOCUMENTS_VIEW)
    assert set(await found(client, caller, "zeta")) == {own, covered}
    allow("documents.confidential.view")
    assert secret in await found(client, caller, "zeta")


async def test_finds_only_ones_own_requests(client: httpx.AsyncClient, library: Library) -> None:
    """Also for whoever oversees approvals: they have the inbox."""
    requester, overseer = await library.person(), await library.person()
    record_id = await numbered_request(
        library.session, library.organization_id, requester, "ZETA-1"
    )
    mine = library.caller(requester, REQUESTS_CREATE)
    assert await found(client, mine, "zeta", entity_type=REQUEST) == [record_id]
    other = library.caller(overseer, REQUESTS_CREATE, "approvals.requests.view")
    assert await found(client, other, "zeta") == []


async def test_ones_own_requests_need_the_permission_to_make_them(
    client: httpx.AsyncClient, library: Library
) -> None:
    requester = await library.person()
    await numbered_request(library.session, library.organization_id, requester, "ZETA-1")
    assert await found(client, library.caller(requester), "zeta") == []


async def test_finds_only_the_events_one_sees(
    client: httpx.AsyncClient, library: Library, agenda: Agenda
) -> None:
    own, others = await library.staff.department(), await library.staff.department()
    guest = await library.person(department_id=own)
    organizer, other = [await library.person(department_id=others) for _ in range(2)]
    private = await agenda.event(organizer, guest, title="Zeta review")
    shared = await agenda.event(organizer, title="Zeta day", visibility="organization")
    of_department = await agenda.event(organizer, title="Zeta stand-up", department_id=own)

    caller = agenda.caller(guest, CALENDAR_VIEW)
    seen = await found(client, caller, "zeta", entity_type=EVENT)
    assert set(seen) == {private, shared, of_department}
    colleague = agenda.caller(other, CALENDAR_VIEW)
    assert await found(client, colleague, "zeta") == [shared]
    without = library.caller(organizer)
    assert await found(client, without, "zeta") == []
