"""Test support for the procurement module: one organization's purchasing, with records made
directly (D-166), as the services would leave them. Everything is synthetic, and the IBANs are of
banks that don't exist."""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any, Final

import httpx

from app.core.config import get_settings
from app.modules.employees.tests.profiles import IBAN
from app.modules.finance.interface import PartnerKind, SourceRef, keep_partner
from app.modules.inventory.tests.support import Stockroom
from app.modules.procurement.models import (
    SUPPLIER,
    Supplier,
    SupplierBankAccount,
    SupplierCategory,
    SupplierContact,
    SupplierEvaluation,
    SupplierPrice,
)
from app.modules.procurement.permissions import PERMISSIONS
from app.modules.procurement.services.sealed import ACCOUNT_NUMBER
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.encryption import secret_box_for
from tests.support.access import Caller

MODULES: Final = (
    *("users", "organizations", "employees", "access", "settings", "approvals"),
    *("notifications", "documents", "search", "finance", "inventory", "procurement"),
)
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
SUPPLIERS: Final = "/api/v1/suppliers"
CATEGORIES: Final = "/api/v1/supplier-categories"
PRICES: Final = "/api/v1/supplier-prices"
ACCOUNTS: Final = "/api/v1/supplier-bank-accounts"
START: Final = date(2026, 1, 1)
DETAILS: Final = {
    "bank_name": "Synthetic Bank",
    "holder_name": "Synthetic Supplies",
    "number_type": "iban",
}


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 6 passes its gate."""
    key = "module.procurement"
    registry.feature_flags[key] = FeatureFlagDefinition(key, default=True)


class PurchasingOffice(Stockroom):
    """The stockroom has the products that suppliers sell."""

    async def supplier_category(self, **values: Any) -> uuid.UUID:
        return await self.add(SupplierCategory(**self.ids(), **self._entry(values)))

    async def supplier(self, **values: Any) -> uuid.UUID:
        number = self.next()
        defaults = {
            "number": f"SUP-TEST-{number:03d}",
            "name_en": f"Synthetic supplier {number:03d}",
        }
        ids, record = self.ids(), defaults | values
        partner_id = await keep_partner(
            self.session,
            self.organization_id,
            PartnerKind.SUPPLIER,
            SourceRef(SUPPLIER, ids["id"]),
            name_en=record["name_en"],
            name_ar=record.get("name_ar"),
            is_active=record.get("status", "active") == "active",
        )
        return await self.add(Supplier(**ids, finance_partner_id=partner_id, **record))

    async def contact(self, supplier_id: uuid.UUID, **values: Any) -> uuid.UUID:
        record = {"name": f"Synthetic contact {self.next():03d}"} | values
        return await self.add(SupplierContact(**self.ids(), supplier_id=supplier_id, **record))

    async def evaluation(self, supplier_id: uuid.UUID, **values: Any) -> uuid.UUID:
        scores = {"quality": 4, "delivery": 3, "price": 5, "service": 4}
        record = {"evaluated_on": START} | scores | values
        return await self.add(SupplierEvaluation(**self.ids(), supplier_id=supplier_id, **record))

    async def price(self, supplier_id: uuid.UUID, **values: Any) -> uuid.UUID:
        record = {"unit_price": "10", "currency_code": "EGP", "valid_from": START} | values
        if "product_id" not in record:
            record["product_id"] = await self.product()
        return await self.add(SupplierPrice(**self.ids(), supplier_id=supplier_id, **record))

    async def account(
        self, supplier_id: uuid.UUID, asked_by: uuid.UUID, **values: Any
    ) -> uuid.UUID:
        """One that waits, or that `approved_by` said yes to."""
        ids = self.ids()
        approved_by = values.pop("approved_by", None)
        if approved_by is not None:
            values |= {"decided_by_id": approved_by, "decided_at": datetime.now(UTC)}
            values |= {"status": "approved"} | values
        sealed = ACCOUNT_NUMBER.seal(secret_box_for(get_settings()), ids["id"], IBAN)
        record = DETAILS | {"number_sealed": sealed, "number_ending": IBAN[-4:]} | values
        return await self.add(
            SupplierBankAccount(**ids, supplier_id=supplier_id, requested_by_id=asked_by, **record)
        )


@dataclass(frozen=True)
class Api:
    """One caller's requests."""

    client: httpx.AsyncClient
    caller: Caller

    async def get(self, url: str, **params: Any) -> httpx.Response:
        return await self.client.get(url, params=params, headers=self.caller.headers)

    async def post(self, url: str, **body: Any) -> httpx.Response:
        return await self.client.post(url, json=body, headers=self.caller.headers)

    async def patch(self, url: str, **body: Any) -> httpx.Response:
        return await self.client.patch(url, json=body, headers=self.caller.headers)

    async def delete(self, url: str) -> httpx.Response:
        return await self.client.delete(url, headers=self.caller.headers)

    async def ids(self, url: str, **params: Any) -> list[str]:
        response = await self.get(url, **params)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]


def made(response: httpx.Response) -> dict[str, Any]:
    assert response.status_code in {200, 201}, response.text
    record: dict[str, Any] = response.json()
    return record
