"""Database rules of the catalogue's tables (DATABASE_SCHEMA §20)."""

import uuid
from decimal import Decimal
from typing import Any

import pytest

from app.modules.inventory.models import (
    Product,
    ProductCategory,
    ProductSpecification,
    UnitOfMeasure,
)
from app.modules.inventory.tests.support import Stockroom
from tests.support.constraints import violated_constraint


async def product_row(stockroom: Stockroom, **values: Any) -> Product:
    """A product that nothing is wrong with, but for `values`."""
    defaults = {
        "number": "PRD-TEST-NEW",
        "kind": "equipment",
        "name_en": "Synthetic",
        "category_id": await stockroom.category(),
        "unit_id": await stockroom.unit(),
    }
    return Product(**stockroom.ids(), **(defaults | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "ck_products_name_present"),
        ({"kind": "vehicle"}, "ck_products_kind"),
        ({"tracking": "batch"}, "ck_products_tracking"),
        ({"status": "lost"}, "ck_products_status"),
        ({"kind": "service", "tracking": "serial"}, "ck_products_service_is_not_tracked"),
        ({"description": "x" * 4001}, "ck_products_description_length"),
        ({"number": "PRD-TEST-TAKEN"}, "uq_products_organization_id_number"),
        ({"barcode": "SYN-TAKEN"}, "uq_products_organization_id_barcode"),
    ],
)
async def test_product_rules(stockroom: Stockroom, values: dict[str, Any], constraint: str) -> None:
    await stockroom.product(number="PRD-TEST-TAKEN", barcode="SYN-TAKEN")
    record = await product_row(stockroom, **values)
    assert await violated_constraint(stockroom.session, record) == constraint


async def test_records_refer_only_to_their_own_organization(
    stockroom: Stockroom, elsewhere: Stockroom
) -> None:
    foreign = {
        "category_id": await elsewhere.category(),
        "unit_id": await elsewhere.unit(),
        "manufacturer_id": await elsewhere.manufacturer(),
    }
    for column, value in foreign.items():
        record = await product_row(stockroom, **{column: value})
        name = await violated_constraint(stockroom.session, record)
        assert name.startswith(f"fk_products_organization_id_{column}"), name
    category = ProductCategory(
        **stockroom.ids(), code="SYN", name_en="S", path="/", parent_id=foreign["category_id"]
    )
    name = await violated_constraint(stockroom.session, category)
    assert name == "fk_product_categories_parent"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"label_en": None}, "ck_product_specifications_label_present"),
        ({"text_value": None}, "ck_product_specifications_one_value"),
        ({"number_value": Decimal(1)}, "ck_product_specifications_one_value"),
        ({"number_unit": "bar"}, "ck_product_specifications_unit_of_number"),
        ({"position": 0}, "ck_product_specifications_position_positive"),
        ({"position": 1}, "uq_product_specifications_product_id_position"),
    ],
)
async def test_specification_rules(
    stockroom: Stockroom, values: dict[str, Any], constraint: str
) -> None:
    product_id = await stockroom.product()
    await stockroom.specification(product_id, 1)
    defaults = {"position": 2, "label_en": "Synthetic", "text_value": "Synthetic"}
    record = ProductSpecification(**stockroom.ids(), product_id=product_id, **(defaults | values))
    assert await violated_constraint(stockroom.session, record) == constraint


async def test_list_entry_rules(stockroom: Stockroom) -> None:
    await stockroom.unit(code="SYN-TAKEN")

    async def broken(**values: Any) -> str:
        defaults = {"code": f"SYN-{uuid.uuid7().hex[-6:]}", "name_en": "S", "decimal_places": 0}
        record = UnitOfMeasure(**stockroom.ids(), **(defaults | values))
        return await violated_constraint(stockroom.session, record)

    assert await broken(name_en=None) == "ck_units_of_measure_name_present"
    assert await broken(decimal_places=5) == "ck_units_of_measure_decimal_places_range"
    assert await broken(status="lost") == "ck_units_of_measure_status"
    assert await broken(code="SYN-TAKEN") == "uq_units_of_measure_organization_id_code"
