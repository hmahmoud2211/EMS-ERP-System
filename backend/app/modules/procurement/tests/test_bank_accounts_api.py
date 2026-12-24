"""The accounts suppliers are paid to: asked for by one person, approved by another (SoD-09,
D-166)."""

import json
import uuid
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.tests.profiles import IBAN, OTHER_IBAN
from app.modules.procurement.models import SupplierBankAccount
from app.modules.procurement.services import bank_accounts
from app.modules.procurement.tests.support import (
    ACCOUNTS,
    DETAILS,
    SUPPLIERS,
    Api,
    PurchasingOffice,
    made,
)
from app.shared.models.audit import AuditEvent
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

ENTITY = "procurement.supplier_bank_account"


@pytest.fixture
async def body(office: PurchasingOffice) -> dict[str, Any]:
    return DETAILS | {"supplier_id": str(await office.supplier()), "number": IBAN}


def url_of(account: dict[str, Any]) -> str:
    return f"{ACCOUNTS}/{account['id']}"


async def act(api: Api, account: dict[str, Any], action: str, **values: Any) -> Any:
    body = {"version": account["version"]} | values
    return await api.post(f"{url_of(account)}/actions/{action}", **body)


async def test_somebody_else_approves_an_account(
    api: Api, other: Api, body: dict[str, Any]
) -> None:
    asked = made(await api.post(ACCOUNTS, **body))
    assert (asked["status"], asked["number_ending"]) == ("pending", IBAN[-4:])
    assert IBAN not in json.dumps(asked)
    assert asked["requested_by"]["id"] == str(api.caller.user_id)
    # Whoever asked holds the same permission, and still doesn't decide.
    for action, values in (("approve", {}), ("reject", {"note": "Synthetic"})):
        refused = await act(api, asked, action, **values)
        assert error_code(refused) == (403, "procurement.own_request")
    assert await other.ids(ACCOUNTS, status="pending") == [asked["id"]]
    approved = made(await act(other, asked, "approve", note="Called the supplier"))
    assert (approved["status"], approved["decision_note"]) == ("approved", "Called the supplier")
    assert approved["decided_by"]["id"] == str(other.caller.user_id)
    again = await act(other, approved, "approve")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_new_details_take_the_place_of_the_old_once_approved(
    api: Api, other: Api, body: dict[str, Any]
) -> None:
    async def status(account: dict[str, Any]) -> str:
        value: str = made(await api.get(url_of(account)))["status"]
        return value

    old = made(await act(other, made(await api.post(ACCOUNTS, **body)), "approve"))
    change = body | {"number": OTHER_IBAN, "replaces_id": old["id"]}
    new = made(await other.post(ACCOUNTS, **change))
    twice = await api.post(ACCOUNTS, **change)
    assert field_errors(twice) == {("replaces_id", "not_unique")}
    # The one who approved the old account asked for the new one, so they don't approve it.
    assert error_code(await act(other, new, "approve")) == (403, "procurement.own_request")
    assert (await status(old), await status(new)) == ("approved", "pending")
    made(await act(api, new, "approve"))
    assert (await status(old), await status(new)) == ("closed", "approved")


async def test_a_rejected_change_leaves_the_old_account(
    api: Api, other: Api, body: dict[str, Any]
) -> None:
    old = made(await act(other, made(await api.post(ACCOUNTS, **body)), "approve"))
    change = body | {"number": OTHER_IBAN, "replaces_id": old["id"]}
    asked = made(await api.post(ACCOUNTS, **change))
    assert field_errors(await act(other, asked, "reject")) == {("note", "required")}
    rejected = made(await act(other, asked, "reject", note="The supplier knows nothing of it"))
    assert rejected["status"] == "rejected"
    assert made(await api.get(url_of(old)))["status"] == "approved"
    # Somebody may ask again.
    asked = made(await api.post(ACCOUNTS, **change))
    assert error_code(await act(other, asked, "cancel")) == (403, "procurement.not_own_request")
    assert made(await act(api, asked, "cancel"))["status"] == "cancelled"


async def test_only_an_approved_account_of_the_supplier_is_replaced(
    api: Api, other: Api, body: dict[str, Any], office: PurchasingOffice
) -> None:
    pending = made(await api.post(ACCOUNTS, **body))
    elses = body | {"supplier_id": str(await office.supplier())}
    foreign = made(await act(other, made(await api.post(ACCOUNTS, **elses)), "approve"))
    for account in (pending, foreign):
        refused = await api.post(ACCOUNTS, **(body | {"replaces_id": account["id"]}))
        assert field_errors(refused) == {("replaces_id", "invalid_reference")}


async def test_an_account_is_taken_out_of_use(api: Api, other: Api, body: dict[str, Any]) -> None:
    asked = made(await api.post(ACCOUNTS, **body))
    assert error_code(await act(api, asked, "close")) == (409, "invalid_state_transition")
    approved = made(await act(other, asked, "approve"))
    closed = made(await act(api, approved, "close"))
    assert (closed["status"], closed["decided_by"]["id"]) == ("closed", str(other.caller.user_id))
    assert error_code(await act(api, closed, "close")) == (409, "invalid_state_transition")


async def test_not_for_a_supplier_out_of_use(api: Api, other: Api, body: dict[str, Any]) -> None:
    asked = made(await api.post(ACCOUNTS, **body))
    made(await api.post(f"{SUPPLIERS}/{body['supplier_id']}/actions/deactivate", version=1))
    refused = await act(other, asked, "approve")
    assert error_code(refused) == (409, "procurement.supplier_inactive")
    assert field_errors(await api.post(ACCOUNTS, **body)) == {("supplier_id", "inactive_reference")}


async def test_the_details_are_checked(
    api: Api, body: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    mistyped = IBAN[:-1] + ("0" if IBAN[-1] != "0" else "1")
    wrong = await api.post(ACCOUNTS, **(body | {"number": mistyped}))
    assert field_errors(wrong) == {("number", "invalid_format")}
    monkeypatch.setattr(bank_accounts, "MAX_ACCOUNTS", 1)
    made(await api.post(ACCOUNTS, **body))
    assert error_code(await api.post(ACCOUNTS, **body)) == (409, "procurement.list_full")


async def test_giving_out_a_number_is_recorded(
    api: Api, other: Api, body: dict[str, Any], db_session: AsyncSession
) -> None:
    asked = made(await api.post(ACCOUNTS, **body))
    assert made(await other.get(f"{url_of(asked)}/number")) == {"number": IBAN}
    actions = await audited_actions(db_session, ENTITY, uuid.UUID(asked["id"]))
    assert actions == [f"{ENTITY}.created", f"{ENTITY}.number_viewed"]
    statement = select(AuditEvent).where(AuditEvent.entity_type == ENTITY)
    events = (await db_session.execute(statement)).scalars().all()
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    for detail in (IBAN, IBAN[-4:], DETAILS["bank_name"], DETAILS["holder_name"]):
        assert detail not in recorded
    record = await db_session.get_one(SupplierBankAccount, uuid.UUID(asked["id"]))
    assert IBAN.encode() not in record.number_sealed


@pytest.mark.parametrize(
    "change",
    [
        "number_ending = '9999'",
        "holder_name = 'Synthetic thief'",
        "requested_by_id = decided_by_id, decided_by_id = requested_by_id",
        "status = 'rejected'",
        "decision_note = 'Synthetic'",
    ],
)
async def test_the_database_keeps_what_was_approved(office: PurchasingOffice, change: str) -> None:
    """Whatever writes to it: the details and the decision are final."""
    asker, approver = await office.person(), await office.person()
    account_id = await office.account(
        await office.supplier(), asker.user_id, approved_by=approver.user_id
    )
    statement = text(f"UPDATE supplier_bank_accounts SET {change} WHERE id = :id")  # noqa: S608
    with pytest.raises(DBAPIError, match=r"never change|is final"):
        async with office.session.begin_nested():
            await office.session.execute(statement, {"id": account_id})
