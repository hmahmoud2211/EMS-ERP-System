"""Importing products from a CSV file (Q-013, D-174). All synthetic."""

import uuid
from dataclasses import dataclass
from typing import Any, Final

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.inventory.models import Product
from app.modules.inventory.permissions import PRODUCTS_MANAGE
from app.modules.inventory.services.imports.service import MAX_ROWS
from app.modules.inventory.tests.support import Stockroom
from app.shared.models.files import FileStatus, StoredFile
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.imports import Cells, Problem, as_csv, problems_in, upload_csv

IMPORTS: Final = "/api/v1/product-imports"
CHECK: Final = f"{IMPORTS}/actions/check"


@dataclass
class Importer:
    client: httpx.AsyncClient
    session: AsyncSession
    storage: ObjectStorage
    caller: Caller

    async def upload(self, *rows: Cells, caller: Caller | None = None, **values: Any) -> str:
        purpose = values.pop("purpose", "inventory.import")
        who = caller or self.caller
        return await upload_csv(self.session, self.storage, who, as_csv(*rows), purpose, **values)

    async def send(self, url: str, file_id: str) -> httpx.Response:
        return await self.client.post(url, headers=self.caller.headers, json={"file_id": file_id})

    async def problems(self, *rows: Cells) -> list[Problem]:
        response = await self.send(CHECK, await self.upload(*rows))
        assert response.status_code == 200, response.text
        return problems_in(response.json())

    async def products(self) -> dict[str, Product]:
        statement = select(Product).where(Product.name_en.like("Synthetic import%"))
        return {
            each.name_en or "": each for each in (await self.session.execute(statement)).scalars()
        }


@pytest.fixture
async def importer(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    storage: ObjectStorage,
    manager: Caller,
    stockroom: Stockroom,
) -> Importer:
    await stockroom.category(code="SENSORS")
    await stockroom.unit(code="PCS")
    await stockroom.unit(code="M", decimal_places=2)
    await stockroom.manufacturer(code="SYN-MAKER")
    return Importer(client, db_session, storage, manager)


def product(number: int = 1, **cells: str) -> Cells:
    name = f"Synthetic import {number}"
    return {"kind": "equipment", "name_en": name, "category": "SENSORS", "unit": "PCS"} | cells


async def test_adds_each_row_as_a_product(importer: Importer) -> None:
    """Codes and choices may be written in any case, and a choice with spaces."""
    meter = product(kind="Spare Part", category="sensors", unit="pcs", manufacturer="syn-maker")
    meter |= {"name_ar": "منتج تجريبي", "tracking": "Serial", "barcode": "6220000000017"}
    meter |= {"part_number": "7ML-5221", "brand": "Synthetic", "model_number": "S-100"}
    file_id = await importer.upload(meter, product(2, unit="m", description="By the metre"))

    checked = await importer.send(CHECK, file_id)
    assert checked.json() == {"products": 2, "issue_count": 0, "issues": []}
    assert await importer.products() == {}

    response = await importer.send(IMPORTS, file_id)
    assert response.status_code == 201, response.text
    assert response.json() == {"products": 2}
    added = await importer.products()
    first, second = added["Synthetic import 1"], added["Synthetic import 2"]
    assert (first.kind, first.tracking, first.status) == ("spare_part", "serial", "active")
    assert (first.barcode, first.part_number, first.name_ar) == (
        "6220000000017",
        "7ML-5221",
        "منتج تجريبي",
    )
    assert first.manufacturer_id is not None
    assert first.category_id == second.category_id
    assert (second.tracking, second.description) == ("none", "By the metre")
    assert first.number != second.number
    file = await importer.session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
    assert file.status == FileStatus.RELEASED


@pytest.mark.parametrize(
    ("cells", "problem"),
    [
        ({"name_en": ""}, ("name_en", "inventory.import.no_name")),
        ({"kind": "gadget"}, ("kind", "invalid_choice")),
        ({"unit": ""}, ("unit", "required")),
        ({"category": "NOWHERE"}, ("category", "imports.unknown_code")),
        ({"manufacturer": "NOBODY"}, ("manufacturer", "imports.unknown_code")),
        ({"barcode": "6.22E+12"}, ("barcode", "inventory.import.rounded_number")),
        ({"part_number": "1,2e+15"}, ("part_number", "inventory.import.rounded_number")),
        ({"kind": "service", "tracking": "lot"}, ("tracking", "invalid_choice")),
    ],
)
async def test_says_what_is_wrong_and_where(
    importer: Importer, cells: Cells, problem: tuple[str, str]
) -> None:
    assert await importer.problems(product(), product(2, **cells)) == [(3, *problem)]


async def test_a_serial_number_needs_a_whole_unit(importer: Importer) -> None:
    [(line, _, code)] = await importer.problems(product(unit="M", tracking="serial"))
    assert (line, code) == (2, "inventory.serial_needs_whole_unit")


async def test_what_is_out_of_use_isnt_chosen(importer: Importer, stockroom: Stockroom) -> None:
    await stockroom.category(code="OLD", status="inactive")
    assert await importer.problems(product(category="OLD")) == [
        (2, "category", "inactive_reference")
    ]


async def test_a_barcode_is_given_once_also_within_the_file(
    importer: Importer, stockroom: Stockroom
) -> None:
    await stockroom.product(barcode="SYN-KEPT")
    rows = [product(1, barcode="SYN-KEPT"), product(2, barcode="SYN-NEW")]
    rows.append(product(3, barcode="SYN-NEW"))
    assert await importer.problems(*rows) == [
        (2, "barcode", "not_unique"),
        (4, "barcode", "not_unique"),
    ]


async def test_one_problem_stops_the_whole_import(importer: Importer) -> None:
    file_id = await importer.upload(product(), product(2, unit="NONE"))
    refused = await importer.send(IMPORTS, file_id)
    assert error_code(refused) == (409, "inventory.import_has_problems")
    assert await importer.products() == {}


async def test_takes_a_limited_number_of_products(importer: Importer) -> None:
    rows = [product(number) for number in range(MAX_ROWS + 1)]
    assert await importer.problems(*rows) == [(None, None, "inventory.import.too_many_rows")]


@pytest.mark.parametrize("url", [CHECK, IMPORTS], ids=["check", "import"])
async def test_takes_only_the_callers_own_upload_for_this(
    importer: Importer, stockroom: Stockroom, url: str
) -> None:
    colleague = stockroom.caller(await stockroom.person(), PRODUCTS_MANAGE)
    files = [
        await importer.upload(product(), caller=colleague),
        await importer.upload(product(), purpose="crm.import"),
    ]
    for file_id in files:
        refused = await importer.send(url, file_id)
        assert field_errors(refused) == {("file_id", "invalid_reference")}
