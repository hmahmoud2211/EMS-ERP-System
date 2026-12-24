"""A product's datasheets from the library (D-125, D-161)."""

import httpx

from app.modules.documents.tests.support import Library
from app.modules.inventory.models import PRODUCT
from app.modules.inventory.permissions import PRODUCTS_MANAGE, VIEW
from app.modules.inventory.tests.support import PRODUCTS, Stockroom
from app.shared.services.scope import DataScope
from tests.support.api import error_code

LINKS = "/api/v1/document-links"


async def test_whoever_manages_products_links_documents_and_whoever_sees_them_reads(
    client: httpx.AsyncClient, stockroom: Stockroom
) -> None:
    library = Library(stockroom.session, stockroom.staff, stockroom.grants)
    keeper, engineer, helper = [await stockroom.person() for _ in range(3)]
    keeping = stockroom.caller(keeper, VIEW, PRODUCTS_MANAGE, "documents.view")
    reading = stockroom.caller(engineer, VIEW, "documents.view")
    stockroom.caller(helper, VIEW, "documents.view")
    helping = stockroom.caller(helper, PRODUCTS_MANAGE, scope=DataScope.BRANCH)
    product_id = await stockroom.product()
    datasheet = await library.document(keeper, title="Synthetic datasheet")
    record = {"record_type": PRODUCT, "record_id": str(product_id)}
    body = record | {"document_id": str(datasheet)}

    for caller in (reading, helping):
        refused = await client.post(LINKS, json=body, headers=caller.headers)
        assert error_code(refused) == (403, "permission_denied")
    linked = await client.post(LINKS, json=body, headers=keeping.headers)
    assert linked.status_code == 201, linked.text
    listing = await client.get(LINKS, params=record, headers=reading.headers)
    assert [item["document"]["id"] for item in listing.json()["items"]] == [str(datasheet)]
    kept = await client.delete(f"{PRODUCTS}/{product_id}", headers=keeping.headers)
    assert error_code(kept) == (409, "record_in_use")
