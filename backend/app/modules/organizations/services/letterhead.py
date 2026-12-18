"""The organization as its documents show who issues them (D-127).

Its trade name, or else its legal name, in the document's language; the legal name under it when
the two differ; the head office's address, telephone, and email; and its registration numbers.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import Branch, Organization
from app.shared.models.reference import Country
from app.shared.services.pdf.frame import Party
from app.shared.services.pdf.text import in_language, isolated
from app.shared.services.records import found


@dataclass(frozen=True)
class Letterhead:
    issuer: Party
    # The organization's own, for the days a document shows.
    timezone: str


async def letterhead(session: AsyncSession, organization_id: uuid.UUID, locale: str) -> Letterhead:
    organization = found(await session.get(Organization, organization_id))
    office = await _headquarters(session, organization_id)
    trade = in_language(organization.trade_name_en, organization.trade_name_ar, locale)
    legal = in_language(organization.legal_name_en, organization.legal_name_ar, locale)
    country = await _country(session, office.country_code if office else None, locale)
    lines = [legal if trade and legal != trade else ""]
    if office is not None:
        lines.append(office.address_line or "")
        lines.append(", ".join(part for part in (office.city, office.region, country) if part))
        lines.append("  ".join(isolated(part) for part in (office.phone, office.email) if part))
    for key, number in (
        ("pdfs.tax_registration_no", organization.tax_registration_no),
        ("pdfs.commercial_registration_no", organization.commercial_registration_no),
    ):
        lines.append(translate(key, locale, {"number": isolated(number)}) if number else "")
    issuer = Party(trade or legal or organization.code, tuple(line for line in lines if line))
    return Letterhead(issuer, organization.timezone)


async def _headquarters(session: AsyncSession, organization_id: uuid.UUID) -> Branch | None:
    statement = select(Branch).where(
        Branch.organization_id == organization_id,
        Branch.is_headquarters,
        Branch.status == RecordStatus.ACTIVE,
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def _country(session: AsyncSession, code: str | None, locale: str) -> str:
    country = await session.get(Country, code) if code else None
    return in_language(country.name_en, country.name_ar, locale) if country else ""
