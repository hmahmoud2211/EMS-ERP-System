"""`/branding`: the organization's brand colours and logo (DESIGN_SYSTEM §6, D-074, D-127)."""

import uuid

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.services.branding import may_read_logo
from app.shared.models.files import FileStatus, StoredFile
from app.shared.registries import get_registry
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.files import stored_file
from tests.support.http import app_of

BRANDING = "/api/v1/branding"
LOGO = "/api/v1/branding/logo"
NONE = {"primary_color": None, "secondary_color": None, "logo_file_id": None}


async def test_the_apps_colours_apply_until_the_organization_sets_its_own(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await client.get(BRANDING, headers=admin.headers)
    assert response.status_code == 200
    assert response.json() == NONE


async def test_colours_are_stored_in_upper_case_for_the_organization_only(
    client: httpx.AsyncClient, grants: GrantTable, admin: Caller, org_b: AccessRecords
) -> None:
    body = {"primary_color": " #0b5fff ", "secondary_color": "#00A86B"}
    response = await client.put(BRANDING, headers=admin.headers, json=body)
    assert response.status_code == 200
    expected = {"primary_color": "#0B5FFF", "secondary_color": "#00A86B", "logo_file_id": None}
    assert response.json() == expected
    assert (await client.get(BRANDING, headers=admin.headers)).json() == expected

    grants.grant(admin.user_id, org_b.organization_id, "settings.view")
    other = await client.get(BRANDING, headers=Caller(admin.user_id, org_b.organization_id).headers)
    assert other.json() == NONE

    cleared = await client.put(
        BRANDING, headers=admin.headers, json={"primary_color": None, "secondary_color": "#00A86B"}
    )
    assert cleared.json() == NONE | {"secondary_color": "#00A86B"}


@pytest.mark.parametrize("color", ["#0B5FF", "0B5FFF", "#0B5FFG", "#0B5FFF00", "blue", ""])
async def test_a_colour_is_six_hex_digits(
    client: httpx.AsyncClient, admin: Caller, color: str
) -> None:
    response = await client.put(
        BRANDING, headers=admin.headers, json={"primary_color": color, "secondary_color": None}
    )
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {("primary_color", "invalid_format")}


def designer(grants: GrantTable, org: AccessRecords) -> Caller:
    """The organization's own account, which a file can name as its uploader."""
    caller = Caller(org.user_id, org.organization_id)
    grants.grant(caller.user_id, org.organization_id, "settings.view", "settings.branding.manage")
    return caller


async def logo_upload(
    session: AsyncSession,
    organization_id: uuid.UUID,
    uploader: uuid.UUID,
    purpose: str = "settings.logo",
) -> uuid.UUID:
    return await stored_file(
        session,
        organization_id,
        uploader,
        purpose=purpose,
        file_name="logo.png",
        content_type="image/png",
    )


async def test_the_logo_is_an_upload_of_whoever_sets_it_and_replaces_the_one_before(
    client: httpx.AsyncClient, db_session: AsyncSession, grants: GrantTable, org_a: AccessRecords
) -> None:
    caller = designer(grants, org_a)
    first = await logo_upload(db_session, org_a.organization_id, caller.user_id)
    second = await logo_upload(db_session, org_a.organization_id, caller.user_id)
    response = await client.put(LOGO, headers=caller.headers, json={"file_id": str(first)})
    assert response.status_code == 200, response.text
    assert response.json() == NONE | {"logo_file_id": str(first)}
    replaced = await client.put(LOGO, headers=caller.headers, json={"file_id": str(second)})
    assert replaced.json()["logo_file_id"] == str(second)
    shown = await client.get(BRANDING, headers=caller.headers)
    assert shown.json()["logo_file_id"] == str(second)
    assert await status_of(db_session, first) == FileStatus.RELEASED

    removed = await client.delete(LOGO, headers=caller.headers)
    assert removed.status_code == 204
    assert (await client.get(BRANDING, headers=caller.headers)).json() == NONE
    assert await status_of(db_session, second) == FileStatus.RELEASED


async def test_the_logo_is_not_somebody_elses_upload_or_one_for_something_else(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    caller = designer(grants, org_a)
    for file_id in (
        await logo_upload(db_session, org_a.organization_id, org_b.user_id),
        await logo_upload(
            db_session, org_a.organization_id, caller.user_id, purpose="employees.photo"
        ),
    ):
        response = await client.put(LOGO, headers=caller.headers, json={"file_id": str(file_id)})
        assert error_code(response) == (422, "validation_error")
        assert field_errors(response) == {("file_id", "invalid_reference")}
    assert (await client.get(BRANDING, headers=caller.headers)).json() == NONE


async def test_any_member_may_download_the_logo(client: httpx.AsyncClient) -> None:
    files = get_registry(app_of(client)).files
    assert [kind.content_type for kind in files.purposes["settings.logo"].kinds] == [
        "image/jpeg",
        "image/png",
        "image/webp",
    ]
    assert files.owners["settings.branding"] is may_read_logo


async def status_of(session: AsyncSession, file_id: uuid.UUID) -> str:
    return (
        await session.execute(select(StoredFile.status).where(StoredFile.id == file_id))
    ).scalar_one()
