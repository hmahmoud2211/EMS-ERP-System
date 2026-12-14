"""Companies and legal entities: creation, group structure, updates, and status actions."""

from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.modules.organizations.tests.endpoints import ORGANIZATION_BODY
from app.modules.organizations.tests.factories import OrgRecords
from app.modules.organizations.tests.helpers import error_code, field_errors
from app.shared.models.reference import Currency
from tests.support.access import Caller

URL = "/api/v1/organizations"


def _url(records: OrgRecords) -> str:
    return f"{URL}/{records.organization_id}"


async def _set_parent(
    client: httpx.AsyncClient, caller: Caller, child: OrgRecords, parent: OrgRecords | None
) -> httpx.Response:
    current = (await client.get(_url(child), headers=caller.headers)).json()
    parent_id = str(parent.organization_id) if parent else None
    body = {"version": current["version"], "parent_organization_id": parent_id}
    return await client.patch(_url(child), headers=caller.headers, json=body)


async def _action(
    client: httpx.AsyncClient, caller: Caller, records: OrgRecords, action: str
) -> httpx.Response:
    current = (await client.get(_url(records), headers=caller.headers)).json()
    url = f"{_url(records)}/actions/{action}"
    return await client.post(url, headers=caller.headers, json={"version": current["version"]})


async def test_creates_an_organization(client: httpx.AsyncClient, group_admin: Caller) -> None:
    body = ORGANIZATION_BODY | {"code": " syn-new ", "legal_name_ar": "شركة جديدة تجريبية"}
    response = await client.post(URL, headers=group_admin.headers, json=body)
    assert response.status_code == 201
    created: dict[str, Any] = response.json()
    assert response.headers["Location"] == f"{URL}/{created['id']}"
    assert created["code"] == "SYN-NEW"  # Codes are trimmed and stored upper-case.
    assert (created["status"], created["version"]) == ("active", 1)
    assert created["base_currency_code"] == "EGP"
    assert created["fiscal_year_start_month"] == 7
    assert created["parent_organization"] is None
    fetched = await client.get(f"{URL}/{created['id']}", headers=group_admin.headers)
    assert fetched.json() == created


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"legal_name_en": None}, {("legal_name_en", "required"), ("legal_name_ar", "required")}),
        ({"country_code": "ZZ"}, {("country_code", "invalid_reference")}),
        ({"base_currency_code": "ZZZ"}, {("base_currency_code", "invalid_reference")}),
        ({"timezone": "Mars/Olympus_Mons"}, {("timezone", "invalid_format")}),
        ({"default_locale": "fr"}, {("default_locale", "invalid_choice")}),
        ({"fiscal_year_start_month": 13}, {("fiscal_year_start_month", "out_of_range")}),
        ({"code": "bad code!"}, {("code", "invalid_format")}),
    ],
)
async def test_rejects_invalid_organizations(
    client: httpx.AsyncClient,
    group_admin: Caller,
    changes: dict[str, Any],
    expected: set[tuple[str, str]],
) -> None:
    response = await client.post(URL, headers=group_admin.headers, json=ORGANIZATION_BODY | changes)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == expected


async def test_names_any_of_lists_both_fields(
    client: httpx.AsyncClient, group_admin: Caller
) -> None:
    body = ORGANIZATION_BODY | {"legal_name_en": None}
    details = (await client.post(URL, headers=group_admin.headers, json=body)).json()["error"]
    assert {tuple(d["params"]["any_of"]) for d in details["details"]} == {
        ("legal_name_en", "legal_name_ar")
    }


async def test_rejects_an_inactive_currency(
    client: httpx.AsyncClient, db_session: AsyncSession, group_admin: Caller
) -> None:
    currency = Currency(
        code="XTS",
        name_en="Synthetic test currency",
        name_ar="عملة تجريبية",
        symbol="T",
        minor_units=2,
    )
    db_session.add(currency)  # XTS is the ISO 4217 code reserved for testing; inactive by default.
    await db_session.commit()
    body = ORGANIZATION_BODY | {"base_currency_code": "xts"}
    response = await client.post(URL, headers=group_admin.headers, json=body)
    assert field_errors(response) == {("base_currency_code", "inactive_reference")}


async def test_organization_codes_are_unique(
    client: httpx.AsyncClient, group_admin: Caller
) -> None:
    body = ORGANIZATION_BODY | {"code": "syn001"}  # Organization A's code, in another case.
    response = await client.post(URL, headers=group_admin.headers, json=body)
    assert error_code(response) == (409, "duplicate_record")
    assert field_errors(response) == {("code", "not_unique")}


async def test_a_group_wide_caller_lists_every_organization(
    client: httpx.AsyncClient, group_admin: Caller, org_a: OrgRecords, org_b: OrgRecords
) -> None:
    params = {"include_total": "true", "sort": "-code"}
    body = (await client.get(URL, headers=group_admin.headers, params=params)).json()
    assert [item["id"] for item in body["items"]] == [
        str(org_b.organization_id),
        str(org_a.organization_id),
    ]
    assert body["page"]["total"] == 2


async def test_updates_fields_and_checks_the_version(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    body = {"version": 1, "trade_name_en": "Synthetic Trade", "tax_registration_no": None}
    updated = await client.patch(_url(org_a), headers=admin.headers, json=body)
    assert updated.status_code == 200
    assert (updated.json()["trade_name_en"], updated.json()["version"]) == ("Synthetic Trade", 2)

    stale = await client.patch(_url(org_a), headers=admin.headers, json=body)
    assert error_code(stale) == (409, "version_conflict")
    assert stale.json()["error"]["details"][0]["params"] == {"current_version": 2}


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"version": 1, "timezone": None}, {("timezone", "required")}),
        ({"version": 1, "base_currency_code": "USD"}, {("base_currency_code", "unknown_field")}),
        ({"trade_name_en": "No version"}, {("version", "required")}),
        ({"version": 1, "legal_name_en": None, "legal_name_ar": None}, None),
    ],
)
async def test_rejects_invalid_updates(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: OrgRecords,
    body: dict[str, Any],
    expected: set[tuple[str, str]] | None,
) -> None:
    """The base currency is fixed at creation; a record keeps at least one legal name."""
    response = await client.patch(_url(org_a), headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    expected = expected or {("legal_name_en", "required"), ("legal_name_ar", "required")}
    assert field_errors(response) == expected


async def test_only_a_group_wide_caller_changes_the_group_structure(
    client: httpx.AsyncClient,
    admin: Caller,
    group_admin: Caller,
    org_a: OrgRecords,
    org_b: OrgRecords,
) -> None:
    refused = await _set_parent(client, admin, org_a, org_a)
    assert error_code(refused) == (403, "permission_denied")

    moved = await _set_parent(client, group_admin, org_b, org_a)
    assert moved.status_code == 200
    assert moved.json()["parent_organization"]["id"] == str(org_a.organization_id)

    for child, parent in ((org_a, org_b), (org_a, org_a)):
        cycle = await _set_parent(client, group_admin, child, parent)
        assert error_code(cycle) == (422, "organizations.hierarchy_cycle")

    detached = await _set_parent(client, group_admin, org_b, None)
    assert detached.json()["parent_organization"] is None


async def test_status_follows_the_group_structure(
    client: httpx.AsyncClient, group_admin: Caller, org_a: OrgRecords, org_b: OrgRecords
) -> None:
    """A parent stays active while a child is; a child can't be active under an inactive parent."""
    await _set_parent(client, group_admin, org_b, org_a)
    blocked = await _action(client, group_admin, org_a, "deactivate")
    assert error_code(blocked) == (409, "organizations.active_dependents")

    assert (await _action(client, group_admin, org_b, "deactivate")).status_code == 200
    parent = await _action(client, group_admin, org_a, "deactivate")
    assert parent.json()["status"] == "inactive"

    orphan = await _action(client, group_admin, org_b, "activate")
    assert error_code(orphan) == (409, "organizations.parent_inactive")
    again = await _action(client, group_admin, org_a, "deactivate")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_an_inactive_parent_cannot_be_chosen(
    client: httpx.AsyncClient, group_admin: Caller, org_a: OrgRecords, org_b: OrgRecords
) -> None:
    await _action(client, group_admin, org_a, "deactivate")
    response = await _set_parent(client, group_admin, org_b, org_a)
    assert field_errors(response) == {("parent_organization_id", "inactive_reference")}


async def test_errors_are_translated(
    client: httpx.AsyncClient, group_admin: Caller, org_a: OrgRecords
) -> None:
    headers = group_admin.headers | {"Accept-Language": "ar"}
    current = (await client.get(_url(org_a), headers=headers)).json()
    body = {"version": current["version"], "parent_organization_id": str(org_a.organization_id)}
    response = await client.patch(_url(org_a), headers=headers, json=body)
    assert error_code(response) == (422, "organizations.hierarchy_cycle")
    message = translate("errors.organizations.hierarchy_cycle", "ar")
    assert response.json()["error"]["message"] == message != "errors.organizations.hierarchy_cycle"
    assert response.headers["Content-Language"] == "ar"
