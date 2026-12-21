"""What becomes of a tender: `/tenders/{id}/actions/*` (D-129, BUSINESS_WORKFLOWS A6).

    open -submit-> submitted -award-> awarded, or -lose-> lost
    open -decline-> declined (no bid)
    open or submitted -cancel-> cancelled (by the issuer)

Handing it in and its result need `tenders.submit`; not bidding and a cancellation, `update`. The
days are the issuer's: not in the future, and not before it was handed in.
"""

import uuid
from datetime import UTC, date, datetime

from app.core.exceptions import FieldErrorCode
from app.modules.tenders import permissions
from app.modules.tenders.enums import TENDER
from app.modules.tenders.exceptions import TenderError, tender_error
from app.modules.tenders.models import Tender
from app.modules.tenders.schemas.tenders import (
    TenderAward,
    TenderDecline,
    TenderOutcome,
    TenderSubmit,
)
from app.modules.tenders.services.access import TenderDesk
from app.modules.tenders.services.checks import invalid, today
from app.modules.tenders.services.offers import Offers


class TenderOutcomes:
    def __init__(self, desk: TenderDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def submit(self, tender_id: uuid.UUID, payload: TenderSubmit) -> Tender:
        tender = await self.desk.to_change(tender_id, permissions.SUBMIT, payload.version)
        status = TENDER.target("submit", tender.status)
        now = datetime.now(UTC)
        submitted_at = payload.submitted_at or now
        if submitted_at > now:
            raise invalid("submitted_at", FieldErrorCode.OUT_OF_RANGE)
        if submitted_at > tender.submission_due_at:
            raise tender_error(TenderError.DEADLINE_PASSED)
        revision_no = await Offers(self.desk).ready(tender)
        tender.status, tender.submitted_at = status, submitted_at
        tender.submitted_revision_no = revision_no
        return await self._committed(tender)

    async def award(self, tender_id: uuid.UUID, payload: TenderAward) -> Tender:
        tender = await self._closing(tender_id, "award", payload, permissions.SUBMIT)
        tender.awarded_value = payload.awarded_value
        return await self._committed(tender)

    async def lose(self, tender_id: uuid.UUID, payload: TenderOutcome) -> Tender:
        tender = await self._closing(tender_id, "lose", payload, permissions.SUBMIT)
        return await self._committed(tender)

    async def decline(self, tender_id: uuid.UUID, payload: TenderDecline) -> Tender:
        tender = await self._closing(tender_id, "decline", payload, permissions.UPDATE)
        return await self._committed(tender)

    async def cancel(self, tender_id: uuid.UUID, payload: TenderOutcome) -> Tender:
        tender = await self._closing(tender_id, "cancel", payload, permissions.UPDATE)
        return await self._committed(tender)

    async def _closing(
        self,
        tender_id: uuid.UUID,
        action: str,
        payload: TenderOutcome | TenderDecline,
        permission: str,
    ) -> Tender:
        tender = await self.desk.to_change(tender_id, permission, payload.version)
        status = TENDER.target(action, tender.status)
        outcome_on = payload.outcome_on or today()
        if outcome_on > today() or outcome_on < _handed_in_on(tender):
            raise invalid("outcome_on", FieldErrorCode.OUT_OF_RANGE)
        tender.status, tender.outcome_on, tender.outcome_note = status, outcome_on, payload.note
        return tender

    async def _committed(self, tender: Tender) -> Tender:
        await self.session.commit()
        await self.session.refresh(tender)
        return tender


def _handed_in_on(tender: Tender) -> date:
    return tender.submitted_at.astimezone(UTC).date() if tender.submitted_at else date.min
