"""The synthetic product catalogue (inventory_data), made through the module's own rules. The units
and most of the categories are those that every organization starts with."""

import uuid
from functools import partial

from sqlalchemy import select

from app.cli.inputs import CliError
from app.cli.seed.inventory_data import CATEGORIES, ITEMS, MANUFACTURERS, Item, Value
from app.cli.seed.seeding import Seeding
from app.modules.inventory import permissions
from app.modules.inventory.models import Manufacturer, Product, ProductCategory, UnitOfMeasure
from app.modules.inventory.schemas.catalogs import ManufacturerCreate, ProductCategoryCreate
from app.modules.inventory.schemas.products import ProductCreate
from app.modules.inventory.services.catalogs import ManufacturerService, ProductCategoryService
from app.modules.inventory.services.products import ProductService


async def seed_inventory(seeding: Seeding) -> None:
    access = seeding.access(permissions.PRODUCTS_MANAGE)
    makers = ManufacturerService(seeding.session, access)
    for code, name_en, name_ar in MANUFACTURERS:
        maker = ManufacturerCreate(code=code, name_en=name_en, name_ar=name_ar, country_code="EG")
        create = partial(makers.create, maker)
        await seeding.ensure("manufacturers", code, Manufacturer, create)
    for category in CATEGORIES:
        create_category = partial(_category, seeding, *category)
        await seeding.ensure("product categories", category[0], ProductCategory, create_category)
    for item in ITEMS:
        create_item = partial(_product, seeding, item)
        await seeding.ensure("products", item.name_en, Product, create_item, by="name_en")


async def _category(
    seeding: Seeding, code: str, parent: str, name_en: str, name_ar: str
) -> ProductCategory:
    access = seeding.access(permissions.PRODUCTS_MANAGE)
    parents = await _ids(seeding, ProductCategory)
    return await ProductCategoryService(seeding.session, access).create(
        ProductCategoryCreate(
            code=code, name_en=name_en, name_ar=name_ar, parent_id=_known(parents, parent)
        )
    )


async def _product(seeding: Seeding, item: Item) -> Product:
    access = seeding.access(permissions.PRODUCTS_MANAGE)
    payload = ProductCreate.model_validate(
        {
            "kind": item.kind,
            "name_en": item.name_en,
            "name_ar": item.name_ar,
            "category_id": _known(await _ids(seeding, ProductCategory), item.category),
            "unit_id": _known(await _ids(seeding, UnitOfMeasure), item.unit),
            "tracking": item.tracking,
            "manufacturer_id": seeding.ids[item.maker] if item.maker else None,
            "model_number": item.model,
            "barcode": item.barcode,
            "description": "Synthetic product for the demo organization.",
            "specifications": [
                {"label_en": en, "label_ar": ar, _field(value): _sent(value), "number_unit": unit}
                for en, ar, value, unit in item.specifications
            ],
        }
    )
    return await ProductService(seeding.session, access).create(payload)


def _field(value: Value) -> str:
    # A boolean is an integer too, so it is asked about first.
    if isinstance(value, bool):
        return "yes_no_value"
    return "number_value" if isinstance(value, int) else "text_value"


def _sent(value: Value) -> bool | str:
    """A number as decimal text, as the API takes one."""
    return value if isinstance(value, bool) else str(value)


async def _ids(
    seeding: Seeding, model: type[ProductCategory] | type[UnitOfMeasure]
) -> dict[str, uuid.UUID]:
    statement = select(model.code, model.id).where(model.organization_id == seeding.organization_id)
    return {row.code: row.id for row in await seeding.session.execute(statement)}


def _known(ids: dict[str, uuid.UUID], code: str) -> uuid.UUID:
    """Somebody may have renamed or deleted what the organization started with."""
    if code not in ids:
        msg = f"The synthetic catalogue needs {code}, which the demo organization has no more."
        raise CliError(msg)
    return ids[code]
