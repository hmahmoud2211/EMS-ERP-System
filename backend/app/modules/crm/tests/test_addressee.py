"""A customer as a document is addressed to them (D-127)."""

import pytest

from app.core.exceptions import AppError
from app.modules.crm.interface import addressee
from app.modules.crm.tests.support import SalesOffice
from app.shared.services.pdf.frame import Party
from app.shared.services.pdf.text import isolated


async def test_named_in_the_document_language_with_whom_it_is_for(office: SalesOffice) -> None:
    customer_id = await office.customer(
        await office.person(),
        name_ar="شركة المياه التجريبية",
        address="2 Synthetic Road",
        city="Giza",
        country_code="EG",
        tax_registration_no="999-888-777",
    )
    contact_id = await office.contact(customer_id, name="Synthetic Engineer", job_title="Buyer")
    organization_id = office.organization_id

    english = await addressee(office.session, organization_id, customer_id, contact_id, "en")
    assert english.party.name.startswith("Synthetic customer")
    assert english.party.lines == (
        "2 Synthetic Road",
        "Giza, Egypt",
        f"Tax registration no. {isolated('999-888-777')}",
    )
    assert english.attention == "Synthetic Engineer, Buyer"
    arabic = await addressee(office.session, organization_id, customer_id, None, "ar")
    assert arabic.party.name == "شركة المياه التجريبية"
    assert arabic.party.lines[1] == "Giza, مصر"
    assert arabic.attention is None


async def test_only_the_customers_own_contact_and_only_in_its_organization(
    office: SalesOffice, elsewhere: SalesOffice
) -> None:
    owner = await office.person()
    customer_id = await office.customer(owner)
    other_contact = await office.contact(await office.customer(owner), name="Not theirs")
    shown = await addressee(
        office.session, office.organization_id, customer_id, other_contact, "en"
    )
    assert shown.party == Party(shown.party.name)
    assert shown.attention is None
    with pytest.raises(AppError):
        await addressee(office.session, elsewhere.organization_id, customer_id, None, "en")
