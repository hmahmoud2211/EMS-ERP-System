"""Bank accounts (D-101): the number is sealed, shown only by its end, and given out by a request of
its own; one account is primary as long as there are any."""

import json
import logging
import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.employees.models import BankAccount
from app.modules.employees.schemas.bank_accounts import is_iban
from app.modules.employees.services.bank_accounts import number_ending
from app.modules.employees.services.sealed import ACCOUNT_NUMBER
from app.modules.employees.tests.endpoints import BANK_ACCOUNTS
from app.modules.employees.tests.profiles import (
    BANK_ACCOUNT,
    IBAN,
    OTHER_IBAN,
    ProfileRecords,
    iban,
)
from app.shared.models.audit import AuditEvent
from app.shared.services.encryption import secret_box_for
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

ENTITY = "employees.bank_account"
VIEWED = f"{ENTITY}.number_viewed"


class Accounts:
    """The employee's, who starts with none, through the API."""

    def __init__(self, client: httpx.AsyncClient, caller: Caller, employee_id: uuid.UUID) -> None:
        self.client = client
        self.headers = caller.headers
        self.employee_id = employee_id
        self.url = BANK_ACCOUNTS.format(parent=employee_id)

    async def all(self) -> list[dict[str, Any]]:
        response = await self.client.get(self.url, headers=self.headers)
        assert response.status_code == 200, response.text
        items: list[dict[str, Any]] = response.json()["items"]
        return items

    async def add(self, **values: Any) -> httpx.Response:
        body = BANK_ACCOUNT | values
        return await self.client.post(self.url, headers=self.headers, json=body)

    async def added(self, **values: Any) -> dict[str, Any]:
        response = await self.add(**values)
        assert response.status_code == 201, response.text
        record: dict[str, Any] = response.json()
        return record

    async def edit(self, account: dict[str, Any], **changes: Any) -> httpx.Response:
        body = {"version": account["version"], **changes}
        url = f"{self.url}/{account['id']}"
        return await self.client.patch(url, headers=self.headers, json=body)

    async def number(self, account: dict[str, Any]) -> httpx.Response:
        return await self.client.get(f"{self.url}/{account['id']}/number", headers=self.headers)

    async def make_primary(self, account: dict[str, Any]) -> httpx.Response:
        url = f"{self.url}/{account['id']}/actions/make-primary"
        body = {"version": account["version"]}
        return await self.client.post(url, headers=self.headers, json=body)

    async def remove(self, account: dict[str, Any]) -> httpx.Response:
        return await self.client.delete(f"{self.url}/{account['id']}", headers=self.headers)


@pytest.fixture
def accounts(client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords) -> Accounts:
    return Accounts(client, hr, profile_a.employee_id)


async def test_adds_one_and_shows_only_the_end_of_its_number(accounts: Accounts) -> None:
    response = await accounts.add()
    assert response.status_code == 201, response.text
    account = response.json()
    shown = {name: value for name, value in BANK_ACCOUNT.items() if name != "number"}
    assert {name: account[name] for name in shown} == shown
    assert (account["number_ending"], account["is_primary"]) == (IBAN[-4:], True)
    assert "number" not in account
    assert IBAN not in response.text
    assert await accounts.all() == [account]
    assert (await accounts.number(account)).json() == {"number": IBAN}


async def test_the_rest_is_optional(accounts: Accounts) -> None:
    account = await accounts.added(swift_code=None, currency_code=None)
    assert (account["swift_code"], account["currency_code"]) == (None, None)


class TestTheNumber:
    @pytest.mark.parametrize(
        ("kind", "typed", "kept"),
        [
            ("iban", f" {IBAN[:4].lower()} {IBAN[4:8]}-{IBAN[8:]}", IBAN),
            ("local", "0001-2345 6789", "000123456789"),
            ("local", "٠١٢٣٤٥٦٧٨٩", "0123456789"),
            ("local", "12345", "12345"),
            ("local", "9" * 34, "9" * 34),
        ],
    )
    async def test_it_is_kept_without_spaces_and_in_plain_digits(
        self, accounts: Accounts, kind: str, typed: str, kept: str
    ) -> None:
        account = await accounts.added(number_type=kind, number=typed)
        assert (await accounts.number(account)).json() == {"number": kept}

    @pytest.mark.parametrize(
        ("kind", "typed"),
        [
            ("iban", IBAN[:-1] + "9"),
            ("iban", IBAN[:10] + IBAN[11] + IBAN[10] + IBAN[12:-1] + "1"),
            ("iban", "0123456789012345"),
            ("iban", "EG00"),
            ("local", "1234"),
            ("local", "9" * 35),
            ("local", "12345/678"),
            ("local", 12345678),
        ],
    )
    async def test_anything_else_is_refused_without_repeating_it(
        self,
        accounts: Accounts,
        caplog: pytest.LogCaptureFixture,
        kind: str,
        typed: object,
    ) -> None:
        with caplog.at_level(logging.DEBUG):
            refused = await accounts.add(number_type=kind, number=typed)
        assert error_code(refused) == (422, "validation_error")
        ((field, _),) = field_errors(refused)
        assert field == "number"
        assert str(typed) not in refused.text
        assert str(typed) not in "".join(map(str, (vars(record) for record in caplog.records)))

    def test_the_check_digits_of_an_iban(self) -> None:
        """Against the example of ISO 13616, so the test doesn't only agree with itself."""
        assert is_iban("GB82WEST12345698765432")
        assert not is_iban("GB28WEST12345698765432")
        assert is_iban(iban("ZZ", "A" * 11))
        assert not is_iban(iban("ZZ", "A" * 10))
        assert not is_iban(iban("ZZ", "A" * 31))

    @pytest.mark.parametrize(
        ("number", "ending"), [("12345678", "5678"), ("1234567", None), ("12345", None)]
    )
    def test_most_of_it_stays_hidden(self, number: str, ending: str | None) -> None:
        assert number_ending(number) == ending

    async def test_a_number_too_short_shows_nothing(self, accounts: Accounts) -> None:
        account = await accounts.added(number_type="local", number="12345")
        assert account["number_ending"] is None

    async def test_another_number_is_another_account(self, accounts: Accounts) -> None:
        account = await accounts.added()
        refused = await accounts.edit(account, number=OTHER_IBAN, number_type="local")
        fields = {("number", "unknown_field"), ("number_type", "unknown_field")}
        assert field_errors(refused) == fields

    async def test_the_database_has_it_sealed_for_this_account_alone(
        self, accounts: Accounts, db_session: AsyncSession, settings: Settings
    ) -> None:
        first = await accounts.added()
        second = await accounts.added(number=OTHER_IBAN)
        rows = {
            str(row.id): row.number_sealed
            for row in await db_session.execute(select(BankAccount.id, BankAccount.number_sealed))
        }
        assert IBAN.encode() not in rows[first["id"]]
        box = secret_box_for(settings)
        opened = ACCOUNT_NUMBER.open(box, uuid.UUID(first["id"]), rows[first["id"]])
        assert opened == IBAN

        moved = update(BankAccount).where(BankAccount.id == uuid.UUID(second["id"]))
        await db_session.execute(moved.values(number_sealed=rows[first["id"]]))
        await db_session.commit()
        refused = await accounts.number(second)
        assert error_code(refused) == (409, "employees.bank_account_unreadable")
        actions = await audited_actions(db_session, ENTITY, uuid.UUID(second["id"]))
        assert VIEWED not in actions  # It was not given out.

    async def test_every_time_it_is_given_out_is_recorded(
        self, accounts: Accounts, db_session: AsyncSession, hr: Caller
    ) -> None:
        account = await accounts.added()
        await accounts.all()
        for _ in range(2):
            await accounts.number(account)
        actions = await audited_actions(db_session, ENTITY, uuid.UUID(account["id"]))
        assert actions == [f"{ENTITY}.created", VIEWED, VIEWED]
        statement = select(AuditEvent).where(AuditEvent.action == VIEWED)
        for event in (await db_session.execute(statement)).scalars():
            assert event.actor_user_id == hr.user_id
            assert event.details == {"employee_id": str(accounts.employee_id)}


async def test_changes_the_rest(accounts: Accounts) -> None:
    account = await accounts.added()
    changed = await accounts.edit(
        account, bank_name="Synthetic Renamed Bank", swift_code=None, currency_code="usd"
    )
    assert changed.status_code == 200, changed.text
    expected = {"bank_name": "Synthetic Renamed Bank", "swift_code": None, "currency_code": "USD"}
    record = changed.json()
    assert record == account | expected | {"version": 2, "updated_at": record["updated_at"]}
    assert (await accounts.number(account)).json() == {"number": IBAN}
    assert error_code(await accounts.edit(account)) == (409, "version_conflict")
    missing = await accounts.edit(record, bank_name=None, holder_name=None)
    assert field_errors(missing) == {("bank_name", "required"), ("holder_name", "required")}


@pytest.mark.parametrize(
    ("values", "field", "code"),
    [
        ({"currency_code": "ZZZ"}, "currency_code", "invalid_reference"),
        ({"swift_code": "SYNTEG"}, "swift_code", "invalid_format"),
        ({"swift_code": "SYNTEGC0X"}, "swift_code", "invalid_format"),
        ({"number_type": "card"}, "number_type", "invalid_choice"),
        ({"bank_name": ""}, "bank_name", "too_short"),
    ],
)
async def test_refuses_what_cant_be_right(
    accounts: Accounts, values: dict[str, Any], field: str, code: str
) -> None:
    refused = await accounts.add(**values)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {(field, code)}
    assert await accounts.all() == []


class TestThePrimaryOne:
    async def test_the_first_is_until_another_is_made_so(self, accounts: Accounts) -> None:
        first = await accounts.added()
        second = await accounts.added(number=OTHER_IBAN)
        assert (first["is_primary"], second["is_primary"]) == (True, False)

        made = await accounts.make_primary(second)
        assert made.status_code == 200, made.text
        assert (made.json()["is_primary"], made.json()["version"]) == (True, 2)
        listed = [(item["id"], item["is_primary"]) for item in await accounts.all()]
        assert listed == [(second["id"], True), (first["id"], False)]

        again = await accounts.make_primary(made.json())
        assert error_code(again) == (409, "invalid_state_transition")
        stale = await accounts.make_primary(first)
        assert error_code(stale) == (409, "version_conflict")

    async def test_it_goes_last(self, accounts: Accounts) -> None:
        first = await accounts.added()
        second = await accounts.added(number=OTHER_IBAN)
        refused = await accounts.remove(first)
        assert error_code(refused) == (409, "employees.primary_bank_account")
        assert (await accounts.remove(second)).status_code == 204
        assert (await accounts.remove(first)).status_code == 204
        assert await accounts.all() == []
        assert (await accounts.added())["is_primary"] is True

    async def test_a_change_cant_make_it_so(self, accounts: Accounts) -> None:
        await accounts.added()
        second = await accounts.added(number=OTHER_IBAN)
        refused = await accounts.edit(second, is_primary=True)
        assert field_errors(refused) == {("is_primary", "unknown_field")}


async def test_up_to_five(accounts: Accounts) -> None:
    for _ in range(5):
        await accounts.added()
    assert error_code(await accounts.add()) == (409, "employees.list_full")


async def test_the_audit_trail_has_no_values(accounts: Accounts, db_session: AsyncSession) -> None:
    account = await accounts.added()
    changed = await accounts.edit(account, holder_name="Synthetic Other", swift_code="OTHREGC0")
    await accounts.number(account)
    await accounts.remove(changed.json())
    entity_id = uuid.UUID(account["id"])
    statement = select(AuditEvent).where(AuditEvent.entity_id == entity_id)
    events = (await db_session.execute(statement)).scalars().all()
    assert len(events) == 4
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    secrets = {"holder_name", "bank_name", "number", "swift_code"}
    for value in ("Synthetic Other", "OTHREGC0", IBAN[-4:], *(BANK_ACCOUNT[n] for n in secrets)):
        assert value not in recorded
    assert "[REDACTED]" in recorded


async def test_a_repeated_request_adds_one_and_stores_no_number(
    accounts: Accounts, db_session: AsyncSession
) -> None:
    headers = accounts.headers | {"Idempotency-Key": str(uuid.uuid7())}
    answers = [
        await accounts.client.post(accounts.url, headers=headers, json=BANK_ACCOUNT)
        for _ in range(2)
    ]
    assert [answer.status_code for answer in answers] == [201, 201]
    assert answers[0].json() == answers[1].json()
    assert len(await accounts.all()) == 1
    for answer in answers:
        assert answer.headers["Cache-Control"] == "no-store"
        assert IBAN not in answer.text
