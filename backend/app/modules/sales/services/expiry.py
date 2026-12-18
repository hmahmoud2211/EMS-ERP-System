"""Quotations that the customer didn't answer in time (D-126): once the day a sent revision was
valid until has passed, it expires. An answer given in time can still be written down."""

from datetime import date, timedelta
from typing import Final

from sqlalchemy import select

from app.modules.sales.enums import REVISION, RevisionStatus
from app.modules.sales.models import Quotation, QuotationRevision
from app.modules.sales.services.approval import today as utc_today
from app.modules.sales.services.revisions import follow
from app.shared.services.jobs import JobContext, ScheduledJob

BATCH_SIZE: Final = 200


async def expire_quotations(context: JobContext, today: date | None = None) -> int:
    """Returns how many expired, a batch per transaction. The quotation is locked before its
    revision, as every change to it does."""
    today = today or utc_today()
    expired = 0
    while True:
        async with context.sessions() as session:
            statement = (
                select(Quotation, QuotationRevision)
                .join(
                    QuotationRevision,
                    (QuotationRevision.organization_id == Quotation.organization_id)
                    & (QuotationRevision.quotation_id == Quotation.id)
                    & (QuotationRevision.revision_no == Quotation.revision_no),
                )
                .where(
                    Quotation.status == RevisionStatus.SENT,
                    QuotationRevision.status == RevisionStatus.SENT,
                    QuotationRevision.valid_until < today,
                )
                .order_by(Quotation.id)
                .limit(BATCH_SIZE)
                .with_for_update(of=Quotation, skip_locked=True)
            )
            found = (await session.execute(statement)).all()
            for quotation, revision in found:
                revision.status = REVISION.target("expire", revision.status)
                follow(quotation, revision)
            await session.commit()
        expired += len(found)
        if len(found) < BATCH_SIZE:
            return expired


EXPIRY_JOB: Final = ScheduledJob("sales.expire_quotations", timedelta(hours=24), expire_quotations)
