"""Database rules of the sales tables (DATABASE_SCHEMA §18, D-126)."""

import uuid
from decimal import Decimal
from typing import Any

import pytest

from app.modules.sales.models import Quotation, QuotationLine, QuotationRevision, QuotationSection
from app.modules.sales.tests.support import Quoting, days, today
from tests.support.constraints import violated_constraint


async def revision_row(
    quoting: Quoting, first: str = "rejected", **values: Any
) -> QuotationRevision:
    """A second revision that nothing is wrong with, but for `values`, after a first in the status
    `first`."""
    quotation_id = await quoting.quotation(await quoting.person(), first)
    zero = Decimal(0)
    defaults: dict[str, Any] = {
        "quotation_id": quotation_id,
        "revision_no": 2,
        "status": "draft",
        "title": "Synthetic",
        "currency_code": "EGP",
        "subtotal": zero,
        "discount_total": zero,
        "tax_total": zero,
        "total": zero,
        "cost_total": zero,
    }
    return QuotationRevision(**quoting.office.ids(), **(defaults | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "won"}, "ck_quotation_revisions_status"),
        ({"revision_no": 0}, "ck_quotation_revisions_revision_no_positive"),
        ({"revision_no": 1}, "uq_quotation_revisions_organization_id_quotation_id_revision_no"),
        ({"discount_percent": 5, "discount_amount": 5}, "ck_quotation_revisions_one_discount"),
        ({"discount_percent": 101}, "ck_quotation_revisions_discount_percent_range"),
        ({"discount_amount": -1}, "ck_quotation_revisions_discount_amount_not_negative"),
        ({"tax_percent": -1}, "ck_quotation_revisions_tax_percent_range"),
        ({"notes": "x" * 4001}, "ck_quotation_revisions_notes_length"),
        ({"discount_total": 1}, "ck_quotation_revisions_totals_not_negative"),
        ({"currency_code": "ZZZ"}, "fk_quotation_revisions_currency_code_currencies"),
        # The days follow the status: sent, and then answered, not before.
        ({"status": "sent"}, "ck_quotation_revisions_sent_has_day"),
        ({"sent_on": today()}, "ck_quotation_revisions_unsent_has_no_day"),
        ({"status": "accepted", "sent_on": today()}, "ck_quotation_revisions_answered_has_day"),
        (
            {"status": "declined", "sent_on": today(), "answered_on": days(-1)},
            "ck_quotation_revisions_answered_after_sent",
        ),
    ],
)
async def test_revision_rules(quoting: Quoting, values: dict[str, Any], constraint: str) -> None:
    record = await revision_row(quoting, **values)
    assert await violated_constraint(quoting.session, record) == constraint


async def test_one_revision_at_a_time_is_worked_on(quoting: Quoting) -> None:
    record = await revision_row(quoting, "returned")
    assert await violated_constraint(quoting.session, record) == "uq_quotation_revisions_working"


async def test_the_opportunity_is_the_customers(quoting: Quoting) -> None:
    owner = await quoting.person()
    opportunity_id = await quoting.office.opportunity(owner)
    quotation = await quoting.reload(await quoting.quotation(owner))
    record = Quotation(
        **quoting.office.ids(),
        number="QUO-TEST-OTHER",
        customer_id=quotation.customer_id,
        opportunity_id=opportunity_id,
        owner_user_id=owner.user_id,
        revision_no=1,
        title="Synthetic",
        status="draft",
    )
    name = await violated_constraint(quoting.session, record)
    assert name.startswith("fk_quotations_organization_id_customer_id_opportunity"), name


async def line_row(quoting: Quoting, **values: Any) -> QuotationLine:
    revision = await quoting.current(await quoting.quotation(await quoting.person()))
    section_id = (
        await quoting.office.all(QuotationSection, QuotationSection.revision_id == revision.id)
    )[0].id
    defaults: dict[str, Any] = {
        "revision_id": revision.id,
        "section_id": section_id,
        "position": 2,
        "kind": "labor",
        "description": "Synthetic commissioning",
        "unit": "day",
        "quantity": Decimal(1),
        "unit_price": Decimal(100),
        "amount": Decimal(100),
    }
    return QuotationLine(**quoting.office.ids(), **(defaults | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"kind": "magic"}, "ck_quotation_lines_kind"),
        ({"quantity": 0}, "ck_quotation_lines_quantity_positive"),
        ({"unit_price": -1}, "ck_quotation_lines_price_not_negative"),
        ({"unit_cost": -1, "cost_amount": -1}, "ck_quotation_lines_cost_not_negative"),
        ({"unit_cost": 1}, "ck_quotation_lines_cost_has_amount"),
        ({"cost_amount": 1}, "ck_quotation_lines_cost_has_amount"),
        ({"description": " "}, "ck_quotation_lines_description_present"),
        ({"unit": ""}, "ck_quotation_lines_unit_present"),
        ({"position": 0}, "ck_quotation_lines_position_positive"),
    ],
)
async def test_line_rules(quoting: Quoting, values: dict[str, Any], constraint: str) -> None:
    record = await line_row(quoting, **values)
    assert await violated_constraint(quoting.session, record) == constraint


async def test_a_line_is_in_a_section_of_its_own_revision(quoting: Quoting) -> None:
    record = await line_row(quoting)
    other = await quoting.current(await quoting.quotation(await quoting.person()))
    record.revision_id, record.id = other.id, uuid.uuid7()
    name = await violated_constraint(quoting.session, record)
    assert name.startswith("fk_quotation_lines_organization_id_revision_id_section"), name
