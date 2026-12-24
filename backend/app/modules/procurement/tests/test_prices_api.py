"""What suppliers ask for their products: one price on a day, and only for those who may see it
(D-166)."""

import json
import uuid
from typing import Any

import pytest
from sqlalchemy import select

from app.modules.procurement.tests.support import PRICES, SUPPLIERS, Api, PurchasingOffice, made
from app.shared.models.audit import AuditEvent
from tests.support.api import error_code, field_errors


@pytest.fixture
async def body(office: PurchasingOffice) -> dict[str, Any]:
    return {
        "supplier_id": str(await office.supplier()),
        "product_id": str(await office.product()),
        "unit_price": "417.13",
        "currency_code": "EGP",
        "valid_from": "2026-01-01",
        "valid_until": "2026-06-30",
    }


async def test_states_a_price_for_a_product(api: Api, body: dict[str, Any]) -> None:
    extra = {"supplier_part_number": "SYN-7", "min_quantity": "10", "lead_time_days": 14}
    price = made(await api.post(PRICES, **body, **extra))
    assert price["unit_price"] == {"amount": "417.1300", "currency": "EGP"}
    assert (price["min_quantity"], price["lead_time_days"]) == ("10.0000", 14)
    assert (price["supplier"]["id"], price["product"]["id"]) == (
        body["supplier_id"],
        body["product_id"],
    )
    assert price["product"]["unit"]["decimal_places"] == 0
    assert made(await api.get(f"{PRICES}/{price['id']}")) == price
    assert await api.ids(PRICES, q="syn-7") == [price["id"]]


async def test_a_product_has_one_price_on_a_day(api: Api, body: dict[str, Any]) -> None:
    first = made(await api.post(PRICES, **body))
    next_one = body | {"valid_from": "2026-06-30", "valid_until": None}
    assert error_code(await api.post(PRICES, **next_one)) == (409, "procurement.price_overlaps")
    # Another quantity and another currency have prices of their own.
    made(await api.post(PRICES, **(next_one | {"min_quantity": "100"})))
    made(await api.post(PRICES, **(next_one | {"currency_code": "USD"})))
    after = made(await api.post(PRICES, **(next_one | {"valid_from": "2026-07-01"})))
    longer = await api.patch(f"{PRICES}/{first['id']}", version=1, valid_until=None)
    assert error_code(longer) == (409, "procurement.price_overlaps")
    shorter = made(await api.patch(f"{PRICES}/{first['id']}", version=1, valid_until="2026-05-31"))
    assert shorter["valid_until"] == "2026-05-31"
    on = {"product_id": body["product_id"], "currency_code": "EGP"}
    assert await api.ids(PRICES, **on, valid_on="2026-05-31") == [first["id"]]
    assert await api.ids(PRICES, **on, valid_on="2026-06-15") == []
    assert after["id"] in await api.ids(PRICES, **on, valid_on="2030-01-01")


@pytest.mark.parametrize(
    ("values", "error"),
    [
        ({"unit_price": 12.5}, ("unit_price", "invalid_format")),
        ({"unit_price": "-1"}, ("unit_price", "out_of_range")),
        ({"valid_until": "2025-12-31"}, ("valid_until", "out_of_range")),
        ({"currency_code": "ZZZ"}, ("currency_code", "invalid_reference")),
        ({"supplier_id": str(uuid.uuid7())}, ("supplier_id", "invalid_reference")),
        ({"product_id": str(uuid.uuid7())}, ("product_id", "invalid_reference")),
    ],
)
async def test_what_a_price_says(
    api: Api, body: dict[str, Any], values: dict[str, Any], error: tuple[str, str]
) -> None:
    response = await api.post(PRICES, **(body | values))
    assert response.status_code == 422, response.text
    assert field_errors(response) == {error}


async def test_names_only_what_is_in_use_and_the_organizations_own(
    api: Api, body: dict[str, Any], office: PurchasingOffice, elsewhere: PurchasingOffice
) -> None:
    async def refused(**values: uuid.UUID) -> set[tuple[str, str]]:
        named = {name: str(value) for name, value in values.items()}
        return field_errors(await api.post(PRICES, **(body | named)))

    idle_supplier, idle_product = (
        await office.supplier(status="inactive"),
        await office.product(status="inactive"),
    )
    inactive, unknown = "inactive_reference", "invalid_reference"
    assert await refused(supplier_id=idle_supplier) == {("supplier_id", inactive)}
    assert await refused(product_id=idle_product) == {("product_id", inactive)}
    assert await refused(supplier_id=await elsewhere.supplier()) == {("supplier_id", unknown)}
    assert await refused(product_id=await elsewhere.product()) == {("product_id", unknown)}


async def test_prices_are_confidential(
    api: Api, reader: Api, body: dict[str, Any], office: PurchasingOffice
) -> None:
    price = made(await api.post(PRICES, **body))
    made(await api.patch(f"{PRICES}/{price['id']}", version=1, unit_price="518.24"))
    for url in (PRICES, f"{PRICES}/{price['id']}"):
        assert error_code(await reader.get(url)) == (403, "permission_denied")
    seen = await reader.get(f"{SUPPLIERS}/{body['supplier_id']}")
    assert "417.13" not in seen.text
    statement = select(AuditEvent).where(AuditEvent.organization_id == office.organization_id)
    events = (await office.session.execute(statement)).scalars().all()
    assert "procurement.supplier_price" in {event.entity_type for event in events}
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    assert "417.13" not in recorded
    assert "518.24" not in recorded
