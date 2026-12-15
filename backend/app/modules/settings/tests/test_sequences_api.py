"""`/document-sequences`: the organization's number formats and next numbers (D-088)."""

from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.interface import allocate_number
from app.modules.settings.services.numbering import today_in
from app.modules.settings.tests.numbering import (
    INVOICE,
    REQUEST,
    SEQUENCES,
    VOUCHER,
    audit_trail,
    url,
)
from app.shared.services.numbering import DocumentType
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

ZONE = "Africa/Cairo"  # The factories' time zone.
CUSTOM = {"prefix": "REQ/{YY}{MM}/", "padding": 3, "reset_policy": "yearly"}


async def _issue(session: AsyncSession, records: AccessRecords, count: int = 1) -> list[str]:
    """Numbers taken and kept, as a document's own request would."""
    numbers = [
        await allocate_number(session, REQUEST, records.organization_id, today_in(ZONE))
        for _ in range(count)
    ]
    await session.commit()
    return numbers


async def test_every_type_is_listed_with_its_default_until_the_organization_sets_one(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await client.get(SEQUENCES, headers=admin.headers)

    assert response.status_code == 200
    year = str(today_in(ZONE).year)
    assert response.json() == [
        {
            "document_type": "settings.test_invoice",
            "module_id": "settings",
            "gapless": True,
            "by_series": False,
            "customized": False,
            "prefix": "TI-",
            "padding": 6,
            "reset_policy": "never",
            "period": "all",
            "next_number": 1,
            "preview": "TI-000001",
            "series": [],
        },
        {
            "document_type": "settings.test_request",
            "module_id": "settings",
            "gapless": False,
            "by_series": False,
            "customized": False,
            "prefix": "TR-{YYYY}-",
            "padding": 4,
            "reset_policy": "yearly",
            "period": year,
            "next_number": 1,
            "preview": f"TR-{year}-0001",
            "series": [],
        },
        {
            "document_type": "settings.test_voucher",
            "module_id": "settings",
            "gapless": True,
            "by_series": True,
            "customized": False,
            "prefix": "{SERIES}-{FY}-",
            "padding": 4,
            "reset_policy": "fiscal_year",
            "period": f"FY{year}",
            "next_number": None,
            "preview": f"{{SERIES}}-{year}-0001",
            "series": [],
        },
    ]


async def test_the_next_number_follows_the_numbers_issued_in_the_organization(
    client: httpx.AsyncClient,
    admin: Caller,
    grants: GrantTable,
    org_a: AccessRecords,
    org_b: AccessRecords,
    db_session: AsyncSession,
) -> None:
    year = today_in(ZONE).year
    assert await _issue(db_session, org_a, 2) == [f"TR-{year}-0001", f"TR-{year}-0002"]

    sequence = (await client.get(url(REQUEST), headers=admin.headers)).json()
    assert (sequence["next_number"], sequence["preview"]) == (3, f"TR-{year}-0003")

    grants.grant(admin.user_id, org_b.organization_id, "settings.view")
    other = Caller(admin.user_id, org_b.organization_id)
    listed = (await client.get(SEQUENCES, headers=other.headers)).json()
    assert [entry["next_number"] for entry in listed] == [1, 1, None]


async def test_an_unknown_or_malformed_type_is_not_found(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    unknown = await client.get(f"{SEQUENCES}/settings.unknown", headers=admin.headers)
    assert error_code(unknown) == (404, "not_found")
    malformed = await client.get(f"{SEQUENCES}/Not-A-Type", headers=admin.headers)
    assert error_code(malformed) == (400, "malformed_request")


async def test_the_organization_sets_its_own_format_and_it_is_audited(
    client: httpx.AsyncClient,
    admin: Caller,
    grants: GrantTable,
    org_b: AccessRecords,
    db_session: AsyncSession,
) -> None:
    response = await client.put(url(REQUEST), headers=admin.headers, json=CUSTOM)

    assert response.status_code == 200
    today = today_in(ZONE)
    sequence = response.json()
    assert sequence["customized"] is True
    assert sequence["preview"] == f"REQ/{today.year % 100:02d}{today.month:02d}/001"
    trail = await audit_trail(db_session, "settings.document_sequence")
    assert [action for action, _ in trail] == ["settings.document_sequence.created"]

    grants.grant(admin.user_id, org_b.organization_id, "settings.view")
    other = Caller(admin.user_id, org_b.organization_id)
    untouched = (await client.get(url(REQUEST), headers=other.headers)).json()
    assert untouched["customized"] is False


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({**CUSTOM, "prefix": "REQ "}, "prefix"),
        ({**CUSTOM, "prefix": "{YEAR}-"}, "prefix"),
        ({**CUSTOM, "prefix": "R" * 31}, "prefix"),
        ({**CUSTOM, "padding": 0}, "padding"),
        ({**CUSTOM, "padding": 13}, "padding"),
        ({**CUSTOM, "reset_policy": "monthly"}, "reset_policy"),
    ],
)
async def test_a_malformed_format_is_refused(
    client: httpx.AsyncClient, admin: Caller, body: dict[str, Any], field: str
) -> None:
    response = await client.put(url(REQUEST), headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert {name for name, _ in field_errors(response)} == {field}


@pytest.mark.parametrize(
    ("reset_policy", "tokens"), [("yearly", "{YYYY}, {YY}"), ("fiscal_year", "{FY}")]
)
async def test_a_restarting_counter_needs_its_period_in_the_prefix(
    client: httpx.AsyncClient, admin: Caller, reset_policy: str, tokens: str
) -> None:
    body = {"prefix": "REQ-{MM}-", "padding": 4, "reset_policy": reset_policy}
    response = await client.put(url(REQUEST), headers=admin.headers, json=body)

    assert error_code(response) == (422, "validation_error")
    [detail] = response.json()["error"]["details"]
    assert (detail["field"], detail["code"], detail["params"]) == (
        "prefix",
        "invalid_format",
        {"tokens": tokens},
    )
    assert tokens in detail["message"]


async def test_the_reset_policy_is_fixed_once_numbers_are_issued(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, db_session: AsyncSession
) -> None:
    never = {"prefix": "REQ-", "padding": 4, "reset_policy": "never"}
    assert (await client.put(url(REQUEST), headers=admin.headers, json=never)).status_code == 200
    back = {**never, "prefix": "REQ-{YYYY}-", "reset_policy": "yearly"}
    assert (await client.put(url(REQUEST), headers=admin.headers, json=back)).status_code == 200
    await _issue(db_session, org_a)

    changed = await client.put(url(REQUEST), headers=admin.headers, json=never)
    assert error_code(changed) == (409, "settings.sequence_reset_locked")
    renamed = await client.put(
        url(REQUEST), headers=admin.headers, json={**back, "prefix": "RQ-{YY}-"}
    )
    assert renamed.status_code == 200
    assert renamed.json()["next_number"] == 2


async def test_the_next_number_can_be_set_ahead_and_is_audited(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, db_session: AsyncSession
) -> None:
    response = await client.post(
        url(REQUEST, "/actions/set-next-number"), headers=admin.headers, json={"next_number": 1500}
    )

    assert response.status_code == 200
    assert response.json()["next_number"] == 1500
    year = today_in(ZONE).year
    assert await _issue(db_session, org_a) == [f"TR-{year}-1500"]
    # The administrator's change only: taking a number isn't audited, its document is.
    trail = await audit_trail(db_session, "settings.document_sequence_counter")
    changes = {"before": {"last_value": 0}, "after": {"last_value": 1499}}
    assert trail == [("settings.document_sequence_counter.updated", changes)]


@pytest.mark.parametrize("next_number", [1, 2])
async def test_the_next_number_never_goes_back_to_an_issued_one(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: AccessRecords,
    db_session: AsyncSession,
    next_number: int,
) -> None:
    await _issue(db_session, org_a, 2)

    response = await client.post(
        url(REQUEST, "/actions/set-next-number"),
        headers=admin.headers,
        json={"next_number": next_number},
    )

    assert error_code(response) == (409, "settings.sequence_number_issued")
    [detail] = response.json()["error"]["details"]
    assert (detail["field"], detail["code"], detail["params"]) == (
        "next_number",
        "out_of_range",
        {"min": 3},
    )


async def test_a_gapless_series_may_start_anywhere_but_never_skip(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, db_session: AsyncSession
) -> None:
    action = url(INVOICE, "/actions/set-next-number")
    started = await client.post(action, headers=admin.headers, json={"next_number": 700})
    assert started.json()["preview"] == "TI-000700"
    assert await allocate_number(db_session, INVOICE, org_a.organization_id, today_in(ZONE)) == (
        "TI-000700"
    )
    await db_session.commit()

    skipped = await client.post(action, headers=admin.headers, json={"next_number": 702})
    assert error_code(skipped) == (409, "settings.sequence_gapless")
    following = await client.post(action, headers=admin.headers, json={"next_number": 701})
    assert following.status_code == 200
    assert following.json()["next_number"] == 701


@pytest.mark.parametrize("next_number", [0, 1_000_000_000_000])
async def test_the_next_number_is_within_twelve_digits(
    client: httpx.AsyncClient, admin: Caller, next_number: int
) -> None:
    response = await client.post(
        url(REQUEST, "/actions/set-next-number"),
        headers=admin.headers,
        json={"next_number": next_number},
    )
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {("next_number", "out_of_range")}


async def test_a_counter_that_has_issued_nothing_leaves_the_reset_policy_free(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    started = await client.post(
        url(REQUEST, "/actions/set-next-number"), headers=admin.headers, json={"next_number": 1}
    )
    assert started.status_code == 200

    never = {"prefix": "REQ-", "padding": 4, "reset_policy": "never"}
    response = await client.put(url(REQUEST), headers=admin.headers, json=never)

    assert response.status_code == 200
    assert response.json()["period"] == "all"


async def test_a_type_with_series_lists_the_next_number_of_each(
    client: httpx.AsyncClient, admin: Caller, org_a: AccessRecords, db_session: AsyncSession
) -> None:
    today = today_in(ZONE)
    for series in ("GEN", "BANK", "GEN"):
        await allocate_number(db_session, VOUCHER, org_a.organization_id, today, series)
    await db_session.commit()

    sequence = (await client.get(url(VOUCHER), headers=admin.headers)).json()
    assert (sequence["next_number"], sequence["preview"]) == (None, f"{{SERIES}}-{today.year}-0001")
    assert sequence["series"] == [
        {"series": "BANK", "next_number": 2, "preview": f"BANK-{today.year}-0002"},
        {"series": "GEN", "next_number": 3, "preview": f"GEN-{today.year}-0003"},
    ]


async def test_the_next_number_is_set_for_one_series(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    action = url(VOUCHER, "/actions/set-next-number")
    body = {"next_number": 700, "series": "gen"}
    started = await client.post(action, headers=admin.headers, json=body)
    assert [(each["series"], each["next_number"]) for each in started.json()["series"]] == [
        ("GEN", 700)
    ]
    unnamed = await client.post(action, headers=admin.headers, json={"next_number": 700})
    assert field_errors(unnamed) == {("series", "required")}
    other = url(INVOICE, "/actions/set-next-number")
    needless = await client.post(other, headers=admin.headers, json=body)
    assert field_errors(needless) == {("series", "unknown_field")}


@pytest.mark.parametrize(
    ("document_type", "prefix", "tokens"),
    [
        (VOUCHER, "{FY}-", {"tokens": "{SERIES}"}),
        (VOUCHER, "{SERIES}-", {"tokens": "{FY}"}),
        (REQUEST, "{SERIES}-{FY}-", {}),
    ],
)
async def test_the_prefix_names_the_series_exactly_where_there_are_some(
    client: httpx.AsyncClient,
    admin: Caller,
    document_type: DocumentType,
    prefix: str,
    tokens: dict[str, str],
) -> None:
    body = {"prefix": prefix, "padding": 4, "reset_policy": "fiscal_year"}
    response = await client.put(url(document_type), headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    [detail] = response.json()["error"]["details"]
    assert (detail["field"], detail["code"], detail["params"]) == (
        "prefix",
        "invalid_format",
        tokens,
    )


async def test_a_type_with_series_may_have_its_own_format(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    body = {"prefix": "{SERIES}/{YY}/", "padding": 3, "reset_policy": "yearly"}
    response = await client.put(url(VOUCHER), headers=admin.headers, json=body)
    assert response.status_code == 200
    assert response.json()["preview"] == f"{{SERIES}}/{today_in(ZONE).year % 100:02d}/001"
