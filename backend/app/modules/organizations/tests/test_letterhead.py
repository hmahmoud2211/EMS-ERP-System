"""The organization as its documents show who issues them (D-127)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.interface import letterhead
from app.modules.organizations.tests.factories import BranchFactory, OrganizationFactory
from app.shared.services.pdf.frame import Party
from app.shared.services.pdf.text import isolated


async def test_the_trade_name_heads_it_with_the_head_office_and_registration_numbers(
    db_session: AsyncSession,
) -> None:
    organization = await OrganizationFactory().create(
        db_session,
        trade_name_en="Synthetic Controls",
        trade_name_ar="التحكم التجريبي",
        tax_registration_no="100-200-300",
        commercial_registration_no="54321",
    )
    branches = BranchFactory()
    await branches.create(db_session, organization_id=organization.id, address_line="Not here")
    await branches.create(
        db_session,
        organization_id=organization.id,
        is_headquarters=True,
        address_line="1 Synthetic Street",
        city="Cairo",
        phone="+20 2 0000 0000",
        email="office@example.com",
    )

    english = await letterhead(db_session, organization.id, "en")
    assert english.timezone == "Africa/Cairo"
    assert english.issuer == Party(
        "Synthetic Controls",
        (
            organization.legal_name_en or "",
            "1 Synthetic Street",
            "Cairo, Egypt",
            f"{isolated('+20 2 0000 0000')}  {isolated('office@example.com')}",
            f"Tax registration no. {isolated('100-200-300')}",
            f"Commercial registration no. {isolated('54321')}",
        ),
    )
    arabic = await letterhead(db_session, organization.id, "ar")
    assert arabic.issuer.name == "التحكم التجريبي"
    assert arabic.issuer.lines[2] == "Cairo, مصر"
    assert arabic.issuer.lines[-1] == f"رقم السجل التجاري {isolated('54321')}"


async def test_without_a_trade_name_or_head_office_the_legal_name_is_enough(
    db_session: AsyncSession,
) -> None:
    organization = await OrganizationFactory().create(db_session, legal_name_ar=None)
    shown = await letterhead(db_session, organization.id, "ar")
    assert shown.issuer == Party(organization.legal_name_en or "")
