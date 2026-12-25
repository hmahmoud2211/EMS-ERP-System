"""Lines of a quotation that name a product of the catalogue (D-174)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.inventory.models import Product
from app.modules.inventory.tests.support import Stockroom
from app.modules.sales.models import QuotationLine
from app.modules.sales.tests.support import QUOTATIONS, Quoting, act
from app.modules.sales.tests.test_boq_api import SENSOR, add, bill
from tests.support.access import Caller
from tests.support.api import field_errors


@pytest.fixture
def stockroom(quoting: Quoting) -> Stockroom:
    office = quoting.office
    return Stockroom(office.session, office.staff, office.grants)


def _lines(body: dict[str, Any]) -> list[dict[str, Any]]:
    return [line for section in body["revision"]["sections"] for line in section["lines"]]


async def _with_product(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, product_id: uuid.UUID
) -> tuple[uuid.UUID, httpx.Response]:
    quotation_id = await quoting.quotation(await quoting.person())
    [section], _ = await bill(quoting, quotation_id)
    values = SENSOR | {"section_id": str(section.id), "product_id": str(product_id)}
    return quotation_id, await add(client, manager, quotation_id, "lines", **values)


async def test_a_line_names_its_product_and_keeps_its_own_words(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, stockroom: Stockroom
) -> None:
    product_id = await stockroom.product(name_en="Synthetic pressure sensor", kind="spare_part")
    quotation_id, response = await _with_product(client, quoting, manager, product_id)
    assert response.status_code == 201, response.text
    described, named = _lines(response.json())
    assert described["product"] is None
    assert named["product"] == {
        "id": str(product_id),
        "number": named["product"]["number"],
        "kind": "spare_part",
        "name_en": "Synthetic pressure sensor",
        "name_ar": None,
    }
    assert (named["description"], named["unit"]) == ("Synthetic sensor", "pcs")

    # Out of use since then, it stays on the line, whose price may still change.
    product = await stockroom.reload(Product, product_id)
    product.status = "inactive"
    await stockroom.session.commit()
    url = f"{QUOTATIONS}/{quotation_id}/lines/{named['id']}"
    change = {"version": named["version"], "product_id": str(product_id), "unit_price": "5"}
    changed = await client.patch(url, json=change, headers=manager.headers)
    assert changed.status_code == 200, changed.text
    line = _lines(changed.json())[1]
    assert (line["product"]["id"], line["unit_price"]) == (str(product_id), "5.0000")
    # Described by hand from now on.
    cleared = {"version": line["version"], "product_id": None}
    changed = await client.patch(url, json=cleared, headers=manager.headers)
    assert _lines(changed.json())[1]["product"] is None


async def test_only_a_product_in_use_of_the_organization_is_chosen(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, stockroom: Stockroom
) -> None:
    idle = await stockroom.product(status="inactive")
    for product_id, code in ((idle, "inactive_reference"), (uuid.uuid7(), "invalid_reference")):
        _, refused = await _with_product(client, quoting, manager, product_id)
        assert field_errors(refused) == {("product_id", code)}


async def test_the_next_revision_keeps_the_product(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, stockroom: Stockroom
) -> None:
    product_id = await stockroom.product()
    quotation_id = await quoting.quotation(await quoting.person(), "approved")
    _, [line] = await bill(quoting, quotation_id)
    (await quoting.session.get_one(QuotationLine, line.id)).product_id = product_id
    await quoting.session.commit()
    revised = await act(client, quoting, manager, quotation_id, "revise")
    [copied] = _lines(revised.json())
    assert copied["id"] != str(line.id)
    assert copied["product"]["id"] == str(product_id)
