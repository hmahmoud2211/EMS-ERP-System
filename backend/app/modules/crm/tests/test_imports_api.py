"""Importing customers and their contacts from a CSV file (Q-013, D-132). All synthetic."""

import uuid
from dataclasses import dataclass
from typing import Any, Final

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.crm.models import Customer, CustomerContact
from app.modules.crm.services.imports.rows import MAX_ROWS
from app.modules.crm.tests.support import SalesOffice
from app.shared.models.files import FileStatus, StoredFile
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.imports import Cells, Problem, as_csv, problems_in, upload_csv

IMPORTS: Final = "/api/v1/customer-imports"
CHECK: Final = f"{IMPORTS}/actions/check"
BOTH = pytest.mark.parametrize("url", [CHECK, IMPORTS], ids=["check", "import"])


@dataclass
class Importer:
    client: httpx.AsyncClient
    session: AsyncSession
    storage: ObjectStorage
    caller: Caller

    async def upload(self, *rows: Cells, caller: Caller | None = None, **values: Any) -> str:
        content = as_csv(*rows)
        purpose = values.pop("purpose", "crm.import")
        who = caller or self.caller
        return await upload_csv(self.session, self.storage, who, content, purpose, **values)

    async def send(self, url: str, file_id: str) -> httpx.Response:
        return await self.client.post(url, headers=self.caller.headers, json={"file_id": file_id})

    async def check(self, *rows: Cells) -> dict[str, Any]:
        response = await self.send(CHECK, await self.upload(*rows))
        assert response.status_code == 200, response.text
        answer: dict[str, Any] = response.json()
        return answer

    async def problems(self, *rows: Cells) -> list[Problem]:
        return problems_in(await self.check(*rows))


@pytest.fixture
async def importer(
    client: httpx.AsyncClient, db_session: AsyncSession, storage: ObjectStorage, manager: Caller
) -> Importer:
    return Importer(client, db_session, storage, manager)


def customer(ref: str = "C1", **cells: str) -> Cells:
    return {"customer_ref": ref, "name_en": f"Synthetic import {ref}"} | cells


async def _imported(session: AsyncSession) -> dict[str, Customer]:
    statement = select(Customer).where(Customer.name_en.like("Synthetic import%"))
    return {each.name_en or "": each for each in (await session.execute(statement)).scalars()}


async def _contacts(session: AsyncSession, customer_id: uuid.UUID) -> list[tuple[str, bool]]:
    statement = select(CustomerContact.name, CustomerContact.is_primary).where(
        CustomerContact.customer_id == customer_id
    )
    return sorted((name, primary) for name, primary in (await session.execute(statement)).all())


async def test_adds_customers_with_their_contacts(
    importer: Importer, office: SalesOffice, db_session: AsyncSession, manager: Caller
) -> None:
    """A reference and a segment's name may be in any case; the first contact is the primary."""
    await office.entry(name_en="Water utilities", name_ar="مرافق المياه")
    first = customer(kind="Company", segment="water UTILITIES", country="eg", currency="egp")
    first |= {"name_ar": "عميل تجريبي", "phone": "+20 100 000 0001", "contact_name": "Synthetic A"}
    second = {"customer_ref": "c1", "contact_name": "Synthetic B", "contact_job_title": "Buyer"}
    lone = customer("C2", kind="individual", segment="مرافق المياه")
    file_id = await importer.upload(first, second, lone)

    response = await importer.send(IMPORTS, file_id)
    assert response.status_code == 201, response.text
    assert response.json() == {"customers": 2, "contacts": 2}

    added = await _imported(db_session)
    one, two = added["Synthetic import C1"], added["Synthetic import C2"]
    assert (one.kind, one.country_code, one.currency_code) == ("company", "EG", "EGP")
    assert (one.name_ar, one.phone, one.owner_user_id) == (
        "عميل تجريبي",
        "+20 100 000 0001",
        manager.user_id,
    )
    assert one.segment_id == two.segment_id is not None
    assert two.kind == "individual"
    assert await _contacts(db_session, one.id) == [("Synthetic A", True), ("Synthetic B", False)]
    assert await _contacts(db_session, two.id) == []
    # It has names and phone numbers, and nothing needs it any more.
    file = await db_session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
    assert file.status == FileStatus.RELEASED
    again = await importer.send(IMPORTS, file_id)
    assert field_errors(again) == {("file_id", "invalid_reference")}


async def test_a_customers_first_contact_is_primary_on_any_row(
    importer: Importer, db_session: AsyncSession
) -> None:
    file_id = await importer.upload(customer(), {"customer_ref": "C1", "contact_name": "Synthetic"})
    assert (await importer.send(IMPORTS, file_id)).status_code == 201
    one = (await _imported(db_session))["Synthetic import C1"]
    assert await _contacts(db_session, one.id) == [("Synthetic", True)]


async def test_the_check_writes_nothing(importer: Importer, db_session: AsyncSession) -> None:
    answer = await importer.check(customer(contact_name="Synthetic"), customer("C2"))
    assert answer == {"customers": 2, "contacts": 1, "issue_count": 0, "issues": []}
    assert await _imported(db_session) == {}


@pytest.mark.parametrize(
    ("rows", "problems"),
    [
        ([customer(customer_ref="")], [(2, "customer_ref", "crm.import.no_reference")]),
        ([{"customer_ref": "C1", "city": "Cairo"}], [(2, "name_en", "crm.import.no_name")]),
        ([customer(segment="Nowhere")], [(2, "segment", "imports.unknown_name")]),
        ([customer(kind="partner")], [(2, "kind", "invalid_choice")]),
        ([customer(allow_same_name="maybe")], [(2, "allow_same_name", "imports.not_yes_or_no")]),
        ([customer(contact_job_title="Buyer")], [(2, "contact_name", "required")]),
        (
            [customer(), {"customer_ref": "C1", "city": "Cairo", "contact_name": "Synthetic"}],
            [(3, "city", "crm.import.details_on_later_row")],
        ),
        ([customer(), {"customer_ref": "c1"}], [(3, "contact_name", "crm.import.no_contact")]),
        ([{"name_en": "Synthetic import"}], [(1, "customer_ref", "imports.missing_column")]),
    ],
)
async def test_names_the_cell_with_a_problem(
    importer: Importer, rows: list[Cells], problems: list[Problem]
) -> None:
    assert await importer.problems(*rows) == problems


async def test_a_customer_kept_already_is_kept_once(
    importer: Importer, office: SalesOffice, manager: Caller
) -> None:
    """Unless the file says the same name is meant; a name may also be in the file twice."""
    await office.customer(await office.person(), name_en="Synthetic import C1")
    kept = (2, "name_en", "crm.customer_exists")
    assert await importer.problems(customer()) == [kept]
    assert await importer.problems(customer(allow_same_name="yes")) == []
    twice = [customer("C2"), customer("C3", name_en="Synthetic import C2")]
    assert await importer.problems(*twice) == [(3, "name_en", "crm.customer_exists")]


async def test_a_customers_problem_holds_back_its_contacts(importer: Importer) -> None:
    rows = [customer(segment="Nowhere", contact_name="Synthetic A")]
    rows.append({"customer_ref": "C1", "contact_name": "Synthetic B"})
    assert await importer.problems(*rows) == [(2, "segment", "imports.unknown_name")]


async def test_one_problem_stops_the_whole_import(
    importer: Importer, db_session: AsyncSession
) -> None:
    file_id = await importer.upload(customer(), customer("C2", segment="Nowhere"))
    assert error_code(await importer.send(IMPORTS, file_id)) == (409, "crm.import_has_problems")
    assert await _imported(db_session) == {}
    file = await db_session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
    assert file.status != FileStatus.RELEASED


async def test_takes_a_limited_number_of_rows(importer: Importer) -> None:
    rows = [customer(f"C{number}") for number in range(MAX_ROWS + 1)]
    assert await importer.problems(*rows) == [(None, None, "crm.import.too_many_rows")]


@BOTH
async def test_takes_only_the_callers_own_upload_for_this(
    importer: Importer, office: SalesOffice, url: str
) -> None:
    colleague = office.caller(await office.person(), "crm.view", "crm.create")
    files = [
        str(uuid.uuid7()),
        await importer.upload(customer(), caller=colleague),
        await importer.upload(customer(), purpose="employees.import"),
    ]
    for file_id in files:
        refused = await importer.send(url, file_id)
        assert error_code(refused) == (422, "validation_error")
        assert field_errors(refused) == {("file_id", "invalid_reference")}


async def test_a_reader_imports_nothing(
    client: httpx.AsyncClient, importer: Importer, reader: Caller, db_session: AsyncSession
) -> None:
    file_id = await importer.upload(customer(), caller=reader)
    response = await client.post(IMPORTS, headers=reader.headers, json={"file_id": file_id})
    assert error_code(response) == (403, "permission_denied")
    count = select(func.count()).select_from(Customer)
    assert (await db_session.execute(count)).scalar_one() == 0
