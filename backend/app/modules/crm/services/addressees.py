"""A customer as a document is addressed to them (D-127).

Its name in the document's language, or else in the other; its address and country; its tax
registration number; and somebody there to the attention of, with their position. The quotation
named them when it was written, so they are addressed even if they have left since.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.modules.crm.models import Customer, CustomerContact
from app.shared.models.reference import Country
from app.shared.services.pdf.frame import Party
from app.shared.services.pdf.text import in_language, isolated
from app.shared.services.records import found


@dataclass(frozen=True)
class Addressee:
    party: Party
    attention: str | None


async def addressee(
    session: AsyncSession,
    organization_id: uuid.UUID,
    customer_id: uuid.UUID,
    contact_id: uuid.UUID | None,
    locale: str,
) -> Addressee:
    record = await session.get(Customer, customer_id)
    customer = found(record if record and record.organization_id == organization_id else None)
    country = await session.get(Country, customer.country_code) if customer.country_code else None
    place = ", ".join(
        part
        for part in (
            customer.city,
            country and in_language(country.name_en, country.name_ar, locale),
        )
        if part
    )
    number = customer.tax_registration_no
    tax = (
        translate("pdfs.tax_registration_no", locale, {"number": isolated(number)})
        if number
        else ""
    )
    lines = tuple(line for line in (customer.address, place, tax) if line)
    name = in_language(customer.name_en, customer.name_ar, locale) or customer.number
    return Addressee(Party(name, lines), await _attention(session, customer, contact_id))


async def _attention(
    session: AsyncSession, customer: Customer, contact_id: uuid.UUID | None
) -> str | None:
    contact = await session.get(CustomerContact, contact_id) if contact_id else None
    if contact is None or contact.customer_id != customer.id:
        return None
    return ", ".join(part for part in (contact.name, contact.job_title) if part)
