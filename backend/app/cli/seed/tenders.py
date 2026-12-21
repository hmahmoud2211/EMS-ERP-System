"""The synthetic tenders (tenders_data): each is opened and prepared as its owner, through the
module's rules, after the quotations that are their commercial offers (sales)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from functools import partial

from app.cli.runtime import Operator
from app.cli.seed.crm_data import DEALS
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.seeding import Seeding
from app.cli.seed.tenders_data import BIDS, Bid, Step
from app.modules.tenders import permissions
from app.modules.tenders.models import Tender
from app.modules.tenders.schemas.deadlines import DeadlineCreate
from app.modules.tenders.schemas.tenders import TenderCreate, TenderSubmit, TenderUpdate
from app.modules.tenders.services.access import TenderDesk
from app.modules.tenders.services.deadlines import DeadlineService
from app.modules.tenders.services.outcomes import TenderOutcomes
from app.modules.tenders.services.tenders import TenderService


async def seed_tenders(seeding: Seeding) -> None:
    for bid in BIDS:
        create = partial(_tender, seeding, bid)
        await seeding.ensure("tenders", bid.title, Tender, create, by="title")


def _desk(seeding: Seeding, owner: str) -> TenderDesk:
    """The owner's, with the authority of the seed."""
    caller = Operator(seeding.ids[f"{owner}@{EMAIL_DOMAIN}"])
    access = caller.access(seeding.organization_id, permissions.CREATE)
    return TenderDesk(seeding.session, seeding.runtime.registry, access)


def _at(days: int) -> datetime:
    """At ten in the morning, UTC, so many days from now."""
    day = datetime.now(UTC) + timedelta(days=days)
    return day.replace(hour=10, minute=0, second=0, microsecond=0)


async def _tender(seeding: Seeding, bid: Bid) -> Tender:
    desk = _desk(seeding, bid.owner)
    deal = next(each for each in DEALS if each.title == bid.deal)
    service = TenderService(desk)
    tender = await service.create(
        TenderCreate(
            kind=bid.kind,
            title=bid.title,
            customer_id=seeding.ids[deal.customer],
            opportunity_id=seeding.ids[deal.title],
            reference=bid.reference,
            description="Synthetic tender for the demo organization.",
            currency_code=bid.currency,
            estimated_value=Decimal(bid.estimated_value),
            submission_due_at=_at(bid.due_in_days),
            submission_remind_minutes_before=2 * 24 * 60,
            needs_technical_offer=bid.needs_technical_offer,
            needs_commercial_offer=True,
        )
    )
    deadlines = DeadlineService(desk)
    for date in bid.dates:
        await deadlines.create(
            tender.id,
            DeadlineCreate(
                kind=date.kind,
                due_at=_at(date.in_days),
                remind_minutes_before=date.remind_minutes_before,
            ),
        )
    if bid.offer is not None:
        await desk.session.refresh(tender)
        offer = TenderUpdate(version=tender.version, quotation_id=seeding.ids[bid.offer])
        tender = await service.update(tender.id, offer)
    if bid.step is Step.SUBMITTED:
        submit = TenderSubmit(version=tender.version)
        tender = await TenderOutcomes(desk).submit(tender.id, submit)
    return tender
