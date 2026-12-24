"""Database rules of the module's tables (DATABASE_SCHEMA §19)."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.modules.procurement.models import (
    Supplier,
    SupplierBankAccount,
    SupplierCategoryLink,
    SupplierContact,
    SupplierEvaluation,
    SupplierPrice,
)
from app.modules.procurement.tests.support import DETAILS, START, PurchasingOffice
from tests.support.constraints import violated_constraint

NOW = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "ck_suppliers_name_present"),
        ({"status": "lost"}, "ck_suppliers_status"),
        ({"approval_status": "approved"}, "ck_suppliers_approval_decided_by_somebody"),
        ({"approval_decided_at": NOW}, "ck_suppliers_approval_decided_by_somebody"),
        ({"payment_terms_days": -1}, "ck_suppliers_payment_terms_days_range"),
        ({"lead_time_days": 731}, "ck_suppliers_lead_time_days_range"),
        ({"notes": "x" * 4001}, "ck_suppliers_notes_length"),
        ({"number": "SUP-TAKEN"}, "uq_suppliers_organization_id_number"),
        ({"tax_registration_no": "SYN-T"}, "uq_suppliers_organization_id_tax_registration_no"),
    ],
)
async def test_supplier_rules(
    office: PurchasingOffice, values: dict[str, Any], constraint: str
) -> None:
    taken = await office.supplier(number="SUP-TAKEN", tax_registration_no="SYN-T")
    partner_id = (await office.reload(Supplier, taken)).finance_partner_id
    defaults = {"number": "SUP-NEW", "name_en": "S", "finance_partner_id": partner_id}
    record = Supplier(**office.ids(), **(defaults | values))
    assert await violated_constraint(office.session, record) == constraint


async def test_the_approved_list_says_who_decided_and_why_not(office: PurchasingOffice) -> None:
    partner_id = (await office.reload(Supplier, await office.supplier())).finance_partner_id
    decided = {
        "approval_decided_at": NOW,
        "approval_decided_by_id": (await office.person()).user_id,
    }

    async def broken(status: str) -> str:
        values = {"number": "SUP-NEW", "name_en": "S", "finance_partner_id": partner_id}
        record = Supplier(**office.ids(), **values, **decided, approval_status=status)
        return await violated_constraint(office.session, record)

    assert await broken("maybe") == "ck_suppliers_approval_status"
    assert await broken("refused") == "ck_suppliers_refusal_has_a_reason"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"unit_price": "-1"}, "ck_supplier_prices_price_never_negative"),
        ({"min_quantity": "-1"}, "ck_supplier_prices_quantity_never_negative"),
        ({"valid_until": date(2025, 1, 1)}, "ck_supplier_prices_valid_days_in_order"),
        ({"valid_until": date(2026, 2, 1)}, "ex_supplier_prices_no_overlap"),
    ],
)
async def test_price_rules(
    office: PurchasingOffice, values: dict[str, Any], constraint: str
) -> None:
    supplier_id, product_id = await office.supplier(), await office.product()
    if constraint.startswith("ex_"):
        await office.price(supplier_id, product_id=product_id)
    defaults = {"unit_price": "1", "currency_code": "EGP", "valid_from": START}
    record = SupplierPrice(
        **office.ids(), supplier_id=supplier_id, product_id=product_id, **(defaults | values)
    )
    assert await violated_constraint(office.session, record) == constraint


async def test_an_account_is_decided_by_somebody_else(office: PurchasingOffice) -> None:
    asker, approver = await office.person(), await office.person()
    supplier_id = await office.supplier()

    async def broken(**values: Any) -> str:
        defaults = {"number_sealed": b"synthetic", "requested_by_id": asker.user_id}
        record = SupplierBankAccount(
            **office.ids(), supplier_id=supplier_id, **(DETAILS | defaults | values)
        )
        return await violated_constraint(office.session, record)

    own = {"status": "approved", "decided_by_id": asker.user_id, "decided_at": NOW}
    assert await broken(**own) == "ck_supplier_bank_accounts_decided_by_another"
    nobody = "ck_supplier_bank_accounts_decided_by_somebody"
    assert await broken(status="approved") == nobody
    assert await broken(decided_by_id=approver.user_id, decided_at=NOW) == nobody
    assert await broken(number_type="card") == "ck_supplier_bank_accounts_number_type"


async def test_contact_and_evaluation_rules(office: PurchasingOffice) -> None:
    supplier_id = await office.supplier()
    await office.contact(supplier_id, is_primary=True)
    of = {"supplier_id": supplier_id, "name": "Synthetic", "is_primary": True}
    second = SupplierContact(**office.ids(), **of)
    assert await violated_constraint(office.session, second) == "uq_supplier_contacts_primary"
    gone = SupplierContact(**office.ids(), **of, active=False)
    name = await violated_constraint(office.session, gone)
    assert name == "ck_supplier_contacts_primary_is_active"
    scores = {"quality": 0, "delivery": 1, "price": 1, "service": 5}
    low = SupplierEvaluation(**office.ids(), supplier_id=supplier_id, evaluated_on=START, **scores)
    name = await violated_constraint(office.session, low)
    assert name == "ck_supplier_evaluations_quality_range"


async def test_records_refer_only_to_their_own_organization(
    office: PurchasingOffice, elsewhere: PurchasingOffice
) -> None:
    supplier_id, foreign_id = await office.supplier(), await elsewhere.supplier()
    category_id: uuid.UUID = await elsewhere.supplier_category()
    price = {"unit_price": "1", "currency_code": "EGP", "valid_from": START}
    records: dict[str, Any] = {
        "fk_supplier_category_links_category": SupplierCategoryLink(
            **office.ids(), supplier_id=supplier_id, category_id=category_id
        ),
        "fk_supplier_contacts_organization_id_supplier_id_suppliers": SupplierContact(
            **office.ids(), supplier_id=foreign_id, name="Synthetic"
        ),
        "fk_supplier_prices_organization_id_product_id_products": SupplierPrice(
            **office.ids(), supplier_id=supplier_id, product_id=await elsewhere.product(), **price
        ),
    }
    for constraint, record in records.items():
        assert await violated_constraint(office.session, record) == constraint
