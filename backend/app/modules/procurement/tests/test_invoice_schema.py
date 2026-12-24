"""Database rules of suppliers' invoices and landed costs (DATABASE_SCHEMA §19, D-171)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.procurement.models import (
    LandedCost,
    ProcurementSettings,
    SupplierInvoice,
    SupplierInvoiceLine,
)
from app.modules.procurement.tests.support import START, PurchasingOffice
from tests.support.constraints import violated_constraint

NOW = datetime(2026, 1, 5, tzinfo=UTC)


@pytest.fixture
async def person_id(office: PurchasingOffice) -> uuid.UUID:
    return (await office.person()).user_id


@pytest.fixture
async def invoice_id(office: PurchasingOffice, person_id: uuid.UUID) -> uuid.UUID:
    return await office.invoice(
        await office.supplier(), person_id, supplier_invoice_no="Inv 7/26", number="SI-TAKEN"
    )


async def _violated(office: PurchasingOffice, invoice_id: uuid.UUID, **to: Any) -> str:
    record = await office.reload(SupplierInvoice, invoice_id)
    for name, value in to.items():
        setattr(record, name, value)
    return await violated_constraint(office.session, record)


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "matched"}, "exception_has_problems"),
        ({"problems": []}, "exception_has_problems"),
        ({"status": "approved"}, "decided_by_somebody"),
        ({"decided_at": NOW}, "decided_by_somebody"),
        ({"status": "cancelled"}, "cancelled_has_a_reason"),
        ({"cancelled_at": NOW, "cancel_reason": "Synthetic"}, "cancelled_has_a_reason"),
        ({"total": 11}, "total_adds_up"),
        ({"tax_total": -1, "total": 9}, "never_negative"),
        ({"due_date": START.replace(year=2025)}, "due_after_its_date"),
        ({"supplier_invoice_no": " ـ "}, "number_says_something"),
        ({"status": "paid"}, "status"),
    ],
)
async def test_invoice_rules(
    office: PurchasingOffice, invoice_id: uuid.UUID, values: dict[str, Any], constraint: str
) -> None:
    violated = await _violated(office, invoice_id, **values)
    assert violated == f"ck_supplier_invoices_{constraint}"


async def test_nobody_decides_on_what_they_entered(
    office: PurchasingOffice, invoice_id: uuid.UUID, person_id: uuid.UUID
) -> None:
    decided = {"status": "approved", "decided_by_id": person_id, "decided_at": NOW}
    violated = await _violated(office, invoice_id, **decided)
    assert violated == "ck_supplier_invoices_decided_by_another"


async def test_a_suppliers_number_is_taken_once(
    office: PurchasingOffice, invoice_id: uuid.UUID, person_id: uuid.UUID
) -> None:
    first = await office.reload(SupplierInvoice, invoice_id)
    values = {
        "supplier_id": first.supplier_id,
        "invoice_date": START,
        "currency_code": "EGP",
        "entered_by_id": person_id,
        "lines_total": 0,
        "tax_total": 0,
        "rounding": 0,
        "total": 0,
        "status": "matched",
    }
    twin = SupplierInvoice(
        **office.ids(), number="SI-OTHER", supplier_invoice_no="INV7/26", **values
    )
    violated = await violated_constraint(office.session, twin)
    assert violated == "uq_supplier_invoices_supplier_number"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"charge_kind": None}, "goods_or_a_charge"),
        ({"quantity": 1}, "goods_or_a_charge"),
        ({"amount": -1}, "never_negative"),
        ({"charge_kind": "bribe"}, "charge_kind"),
    ],
)
async def test_line_rules(
    office: PurchasingOffice, invoice_id: uuid.UUID, values: dict[str, Any], constraint: str
) -> None:
    line = {"charge_kind": "customs", "amount": 1, "position": 2} | values
    record = SupplierInvoiceLine(**office.ids(), supplier_invoice_id=invoice_id, **line)
    violated = await violated_constraint(office.session, record)
    assert violated == f"ck_supplier_invoice_lines_{constraint}"


async def test_charges_are_spread_once(
    office: PurchasingOffice, invoice_id: uuid.UUID, person_id: uuid.UUID
) -> None:
    def landed(**values: Any) -> LandedCost:
        record = {"supplier_invoice_id": invoice_id, "basis": "value", "exchange_rate": 1}
        record |= {"amount": 10, "spread_by_id": person_id}
        return LandedCost(**office.ids(), **(record | values))

    undone = landed(undone_at=NOW, undone_by_id=person_id)
    await office.add(undone)
    await office.add(landed())
    twice = await violated_constraint(office.session, landed())
    assert twice == "uq_landed_costs_spread_once"
    nobody = await violated_constraint(office.session, landed(undone_at=NOW))
    assert nobody == "ck_landed_costs_undone_by_somebody"


async def test_an_organization_has_one_set_of_tolerances(office: PurchasingOffice) -> None:
    await office.add(ProcurementSettings(**office.ids()))
    twice = await violated_constraint(office.session, ProcurementSettings(**office.ids()))
    assert twice == "uq_procurement_settings_organization_id"
