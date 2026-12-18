"""Sending an approved revision, and the customer's answer (D-126, BUSINESS_WORKFLOWS A5)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.modules.sales.tests.support import QUOTATIONS, Quoting, act, days, today
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_sends_an_approved_revision_today_or_on_the_day_given(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    today_s = await quoting.quotation(owner, "approved")
    response = await act(client, quoting, manager, today_s, "send")
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["revision"]["sent_on"]) == (
        "sent",
        today().isoformat(),
    )
    earlier = await quoting.quotation(owner, "approved")
    revision = await quoting.current(earlier)
    revision.approved_at = datetime.now(UTC) - timedelta(days=3)
    await quoting.session.commit()
    response = await act(client, quoting, manager, earlier, "send", sent_on=days(-2).isoformat())
    assert response.json()["revision"]["sent_on"] == days(-2).isoformat()


@pytest.mark.parametrize(
    "sent_on", [days(1), days(-1)], ids=["in the future", "before it was approved"]
)
async def test_is_sent_between_its_approval_and_today(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, sent_on: object
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "approved")
    response = await act(client, quoting, manager, quotation_id, "send", sent_on=str(sent_on))
    assert field_errors(response) == {("sent_on", "out_of_range")}


async def test_is_not_sent_once_its_validity_passed(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "approved", valid_until=days(-1))
    response = await act(client, quoting, manager, quotation_id, "send")
    assert error_code(response) == (409, "sales.validity_passed")


@pytest.mark.parametrize("status", ["draft", "in_review", "rejected", "accepted"])
async def test_only_an_approved_revision_is_sent(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, status: str
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), status)
    response = await act(client, quoting, manager, quotation_id, "send")
    assert error_code(response) == (409, "invalid_state_transition")


async def test_the_customer_accepts_within_the_validity(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "sent")
    response = await act(
        client, quoting, manager, quotation_id, "accept", note="Synthetic: signed by the customer"
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["status"], body["revision"]["answered_on"], body["revision"]["answer_note"]) == (
        "accepted",
        today().isoformat(),
        "Synthetic: signed by the customer",
    )
    again = await act(client, quoting, manager, quotation_id, "accept")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_accepting_needs_an_idempotency_key(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "sent")
    version = (await quoting.reload(quotation_id)).version
    response = await client.post(
        f"{QUOTATIONS}/{quotation_id}/actions/accept",
        json={"version": version},
        headers=manager.headers,
    )
    assert field_errors(response) == {("Idempotency-Key", "required")}
    key = {"Idempotency-Key": str(uuid.uuid7())}
    first = await client.post(
        f"{QUOTATIONS}/{quotation_id}/actions/accept",
        json={"version": version},
        headers=manager.headers | key,
    )
    retried = await client.post(
        f"{QUOTATIONS}/{quotation_id}/actions/accept",
        json={"version": version},
        headers=manager.headers | key,
    )
    assert (first.status_code, retried.status_code) == (200, 200), retried.text
    assert retried.json() == first.json()


async def test_an_answer_given_in_time_is_written_down_after_it_expired(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "expired", valid_until=days(-2))
    revision = await quoting.current(quotation_id)
    revision.sent_on = days(-5)
    await quoting.session.commit()
    late = await act(client, quoting, manager, quotation_id, "accept")
    assert error_code(late) == (409, "sales.validity_passed")
    response = await act(
        client, quoting, manager, quotation_id, "accept", answered_on=days(-3).isoformat()
    )
    assert response.status_code == 200, response.text
    assert response.json()["revision"]["answered_on"] == days(-3).isoformat()


@pytest.mark.parametrize("action", ["accept", "decline"])
async def test_is_answered_between_the_day_it_was_sent_and_today(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, action: str
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "sent")
    for answered_on in (days(1), days(-1)):
        response = await act(
            client, quoting, manager, quotation_id, action, answered_on=answered_on.isoformat()
        )
        assert field_errors(response) == {("answered_on", "out_of_range")}


async def test_the_customer_declines_with_a_reason(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "expired")
    response = await act(
        client, quoting, manager, quotation_id, "decline", note="Synthetic: over budget"
    )
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["revision"]["answer_note"]) == (
        "declined",
        "Synthetic: over budget",
    )
    revised = await act(client, quoting, manager, quotation_id, "revise")
    assert (revised.json()["revision_no"], revised.json()["status"]) == (2, "draft")
    assert revised.json()["revision"]["sent_on"] is None
