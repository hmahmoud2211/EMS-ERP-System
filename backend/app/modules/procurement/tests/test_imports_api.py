"""Importing suppliers and their contacts from a CSV file (Q-013, D-174). All synthetic.

How rows become one supplier with its contacts is shared with the customers' import, whose tests
cover the rest of it (`crm/tests/test_imports_api.py`).
"""

import uuid
from dataclasses import dataclass
from typing import Any, Final

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.procurement.models import Supplier, SupplierCategoryLink, SupplierContact
from app.modules.procurement.permissions import SUPPLIERS_MANAGE
from app.modules.procurement.tests.support import PurchasingOffice
from app.shared.models.files import FileStatus, StoredFile
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.imports import Cells, Problem, as_csv, problems_in, upload_csv

IMPORTS: Final = "/api/v1/supplier-imports"
CHECK: Final = f"{IMPORTS}/actions/check"


@dataclass
class Importer:
    client: httpx.AsyncClient
    session: AsyncSession
    storage: ObjectStorage
    caller: Caller

    async def upload(self, *rows: Cells, caller: Caller | None = None) -> str:
        who = caller or self.caller
        purpose = "procurement.import"
        return await upload_csv(self.session, self.storage, who, as_csv(*rows), purpose)

    async def send(self, url: str, file_id: str) -> httpx.Response:
        return await self.client.post(url, headers=self.caller.headers, json={"file_id": file_id})

    async def problems(self, *rows: Cells) -> list[Problem]:
        response = await self.send(CHECK, await self.upload(*rows))
        assert response.status_code == 200, response.text
        return problems_in(response.json())

    async def all(self, model: type[Any], *conditions: Any) -> list[Any]:
        return list((await self.session.execute(select(model).where(*conditions))).scalars())

    async def suppliers(self) -> dict[str, Supplier]:
        found = await self.all(Supplier, Supplier.name_en.like("Synthetic import%"))
        return {each.name_en: each for each in found}


@pytest.fixture
def importer(
    client: httpx.AsyncClient, db_session: AsyncSession, storage: ObjectStorage, manager: Caller
) -> Importer:
    return Importer(client, db_session, storage, manager)


def supplier(ref: str = "S1", **cells: str) -> Cells:
    return {"supplier_ref": ref, "name_en": f"Synthetic import {ref}"} | cells


async def test_adds_suppliers_with_their_categories_and_contacts(
    importer: Importer, office: PurchasingOffice
) -> None:
    """They aren't on the approved list, and the ledger knows them."""
    wanted = {
        await office.supplier_category(code="CABLES"),
        await office.supplier_category(code="SENSORS"),
    }
    first = supplier(categories="cables؛ Sensors; CABLES", country="eg", currency="egp")
    first |= {"payment_terms_days": "٣٠", "lead_time_days": "14", "contact_name": "Synthetic A"}
    rows = [first, {"supplier_ref": "s1", "contact_name": "Synthetic B"}, supplier("S2")]
    file_id = await importer.upload(*rows)

    response = await importer.send(IMPORTS, file_id)
    assert response.status_code == 201, response.text
    assert response.json() == {"suppliers": 2, "contacts": 2}
    added = await importer.suppliers()
    one, two = added["Synthetic import S1"], added["Synthetic import S2"]
    assert (one.payment_terms_days, one.lead_time_days) == (30, 14)
    assert (one.country_code, one.currency_code) == ("EG", "EGP")
    assert {one.approval_status, two.approval_status} == {"unreviewed"}
    assert one.finance_partner_id != two.finance_partner_id
    links = await importer.all(SupplierCategoryLink, SupplierCategoryLink.supplier_id == one.id)
    assert {link.category_id for link in links} == wanted
    contacts = await importer.all(SupplierContact, SupplierContact.supplier_id == one.id)
    assert sorted((each.name, each.is_primary) for each in contacts) == [
        ("Synthetic A", True),
        ("Synthetic B", False),
    ]
    file = await importer.session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
    assert file.status == FileStatus.RELEASED


async def test_a_check_writes_nothing(importer: Importer) -> None:
    assert await importer.problems(supplier(contact_name="Synthetic A")) == []
    assert await importer.suppliers() == {}


@pytest.mark.parametrize(
    ("cells", "problem"),
    [
        ({"supplier_ref": ""}, ("supplier_ref", "procurement.import.no_reference")),
        ({"name_en": ""}, ("name_en", "procurement.import.no_name")),
        ({"categories": "CABLES, NOWHERE"}, ("categories", "imports.unknown_code")),
        ({"categories": "CABLES, OLD"}, ("categories", "inactive_reference")),
        ({"payment_terms_days": "a month"}, ("payment_terms_days", "imports.not_a_number")),
        ({"contact_email": "nobody"}, ("contact_name", "required")),
        ({"name_en": "Synthetic kept"}, ("name_en", "procurement.supplier_exists")),
    ],
)
async def test_says_what_is_wrong_and_where(
    importer: Importer, office: PurchasingOffice, cells: Cells, problem: tuple[str, str]
) -> None:
    await office.supplier_category(code="CABLES")
    await office.supplier_category(code="OLD", status="inactive")
    await office.supplier(name_en="Synthetic kept")
    assert (3, *problem) in await importer.problems(supplier(), supplier("S2", **cells))


async def test_later_rows_only_add_contacts(importer: Importer) -> None:
    later = {"supplier_ref": "S1", "city": "Synthetic"}
    assert set(await importer.problems(supplier(), later)) == {
        (3, "city", "procurement.import.details_on_later_row"),
        (3, "contact_name", "procurement.import.no_contact"),
    }


async def test_a_bank_account_doesnt_come_in_by_a_file(importer: Importer) -> None:
    """Somebody else approves one (SoD-09)."""
    assert await importer.problems(supplier(iban="Synthetic")) == [
        (1, "iban", "imports.unknown_column")
    ]


async def test_one_problem_stops_the_whole_import(importer: Importer) -> None:
    file_id = await importer.upload(supplier(), supplier("S2", categories="NOWHERE"))
    refused = await importer.send(IMPORTS, file_id)
    assert error_code(refused) == (409, "procurement.import_has_problems")
    assert await importer.suppliers() == {}


async def test_takes_only_the_callers_own_upload(
    importer: Importer, office: PurchasingOffice
) -> None:
    colleague = office.caller(await office.person(), SUPPLIERS_MANAGE)
    refused = await importer.send(IMPORTS, await importer.upload(supplier(), caller=colleague))
    assert field_errors(refused) == {("file_id", "invalid_reference")}
