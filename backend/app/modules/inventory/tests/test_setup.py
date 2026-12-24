"""What a new organization's catalogue starts with (D-161)."""

import uuid

import httpx
from sqlalchemy import select

from app.modules.inventory.models import ProductCategory, UnitOfMeasure
from app.modules.inventory.services.setup import DEFAULT_CATEGORIES, DEFAULT_UNITS
from app.modules.inventory.tests.support import Stockroom
from app.shared.services.scope import DataScope
from tests.support.access import Caller


async def test_a_new_organization_has_units_and_categories(
    client: httpx.AsyncClient, stockroom: Stockroom
) -> None:
    admin = Caller((await stockroom.person()).user_id, stockroom.organization_id)
    stockroom.grants.grant(
        admin.user_id, stockroom.organization_id, "organizations.create", scope=DataScope.ALL
    )
    body = {
        "code": "SYN-INV",
        "legal_name_en": "Synthetic company",
        "country_code": "EG",
        "base_currency_code": "EGP",
        "timezone": "Africa/Cairo",
        "default_locale": "en",
        "fiscal_year_start_month": 1,
    }
    response = await client.post("/api/v1/organizations", json=body, headers=admin.headers)
    assert response.status_code == 201, response.text
    organization_id = uuid.UUID(response.json()["id"])
    units = select(UnitOfMeasure.code).where(UnitOfMeasure.organization_id == organization_id)
    assert set((await stockroom.session.execute(units)).scalars()) == {
        code for code, *_ in DEFAULT_UNITS
    }
    categories = select(ProductCategory).where(ProductCategory.organization_id == organization_id)
    found = list((await stockroom.session.execute(categories)).scalars())
    assert {category.code for category in found} == {code for code, *_ in DEFAULT_CATEGORIES}
    assert all(category.path == f"/{category.id}/" for category in found)
