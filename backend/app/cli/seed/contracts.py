"""The synthetic contract: the quotation the customer accepted (sales), converted as its owner
through the module's rules, approved by whom its workflow names, the owner's direct manager, and
signed. It has milestones that come to its value, a performance bond, and a variation being
drafted (D-130)."""

from datetime import timedelta
from decimal import Decimal
from functools import partial
from typing import Final

from sqlalchemy import select

from app.cli.runtime import Operator
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.sales import approve
from app.cli.seed.sales_data import OFFERS, Stage
from app.cli.seed.seeding import Seeding
from app.modules.contracts import permissions
from app.modules.contracts.enums import GuaranteeKind
from app.modules.contracts.models import CONTRACT, Contract
from app.modules.contracts.schemas.contracts import (
    ContractSign,
    ContractSubmit,
    CustomerContractCreate,
)
from app.modules.contracts.schemas.guarantees import GuaranteeCreate
from app.modules.contracts.schemas.milestones import MilestoneCreate
from app.modules.contracts.schemas.variations import VariationCreate
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.approval import ContractApprovals
from app.modules.contracts.services.checks import today
from app.modules.contracts.services.contracts import ContractService
from app.modules.contracts.services.guarantees import Guarantees
from app.modules.contracts.services.lifecycle import ContractLifecycle
from app.modules.contracts.services.milestones import Milestones
from app.modules.contracts.services.variations import Variations
from app.modules.sales.models import Quotation
from app.shared.services.rounding import share

# The first part is billed on delivery, the rest on commissioning.
ON_DELIVERY: Final = Decimal(60)


async def seed_contracts(seeding: Seeding) -> None:
    for offer in OFFERS:
        if offer.stage is Stage.ACCEPTED:
            create = partial(_contract, seeding, offer.title, offer.owner)
            await seeding.ensure("contracts", offer.title, Contract, create, by="title")


def _desk(seeding: Seeding, owner: str) -> ContractDesk:
    """The owner's, with the authority of the seed."""
    caller = Operator(seeding.ids[f"{owner}@{EMAIL_DOMAIN}"])
    access = caller.access(seeding.organization_id, permissions.CREATE)
    return ContractDesk(seeding.session, seeding.runtime.registry, access)


async def _contract(seeding: Seeding, title: str, owner: str) -> Contract:
    desk = _desk(seeding, owner)
    quotation = select(Quotation.id).where(
        Quotation.organization_id == seeding.organization_id, Quotation.title == title
    )
    quotation_id = (await seeding.session.execute(quotation)).scalar_one()
    contract = await ContractService(desk).create(
        CustomerContractCreate(
            quotation_id=quotation_id,
            starts_on=today(),
            ends_on=today() + timedelta(days=120),
            advance_percent=Decimal(40),
            retention_percent=Decimal(5),
            warranty_months=12,
            warranty_remind_days_before=30,
        )
    )
    first = share(contract.value, ON_DELIVERY, 2)
    milestones = Milestones(desk)
    for part, amount, days in (
        ("Synthetic delivery of the meters", first, 56),
        ("Synthetic commissioning", contract.value - first, 112),
    ):
        part_due = MilestoneCreate(title=part, amount=amount, due_on=today() + timedelta(days))
        contract = await milestones.add(contract.id, part_due)
    submit = ContractSubmit(version=contract.version)
    contract = await ContractApprovals(desk).submit(contract.id, submit)
    await approve(seeding, CONTRACT, contract.id)
    await desk.session.refresh(contract)
    lifecycle = ContractLifecycle(desk)
    contract = await lifecycle.sign(contract.id, ContractSign(version=contract.version))
    bond = GuaranteeCreate(
        kind=GuaranteeKind.PERFORMANCE,
        issuer="Synthetic Bank of Cairo",
        reference="SYN-LG-0001",
        amount=share(contract.value, Decimal(10), 2),
        issued_on=today(),
        expires_on=today() + timedelta(days=365),
        remind_days_before=30,
        note="Synthetic performance bond, 10% of the value.",
    )
    contract = await Guarantees(desk).add(contract.id, bond)
    extra = VariationCreate(
        title="Synthetic meters for the second hall",
        description="Synthetic: four more meters, and a week more to commission them.",
        amount=Decimal("2400.00"),
        extension_days=7,
        cost_estimate=Decimal("1500.00"),
    )
    await Variations(desk).create(contract.id, extra)
    return contract
