"""A tender's technical and commercial offers (D-129).

The commercial offer is a quotation to the issuer, which goes through the sales module's approval:
the tender is handed in with its current revision approved, sent, or accepted, and keeps the number
of that revision. The technical offer is one of the documents linked to the tender. Unlinking it
clears it, in the database.
"""

import uuid
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.documents.interface import link_of
from app.modules.sales import interface as sales
from app.modules.tenders.exceptions import TenderError, tender_error
from app.modules.tenders.models import TENDER, Tender
from app.modules.tenders.services.access import TenderDesk
from app.modules.tenders.services.checks import invalid

# Those the customer may receive.
_HANDED_OVER: Final = frozenset(
    {sales.RevisionStatus.APPROVED, sales.RevisionStatus.SENT, sales.RevisionStatus.ACCEPTED}
)


class Offers:
    def __init__(self, desk: TenderDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def check_quotation(self, tender: Tender, quotation_id: uuid.UUID | None) -> None:
        if quotation_id is not None:
            desk = self.desk
            await sales.check_offer(
                self.session, desk.registry, desk.caller, tender.customer_id, quotation_id
            )

    async def check_link(self, tender: Tender, link_id: uuid.UUID | None) -> None:
        """One of the tender's own links."""
        if link_id is None:
            return
        link = await link_of(self.session, self.desk.organization_id, link_id)
        if link is None or link[:2] != (TENDER, tender.id):
            raise invalid("technical_link_id")

    async def ready(self, tender: Tender) -> int | None:
        """The revision of the quotation handed in, once the offers the tender asks for are
        there. `409 tenders.offer_missing` or `tenders.offer_unapproved` otherwise."""
        missing = []
        if tender.needs_technical_offer and tender.technical_link_id is None:
            missing.append(field_detail("technical_link_id", FieldErrorCode.REQUIRED))
        if tender.needs_commercial_offer and tender.quotation_id is None:
            missing.append(field_detail("quotation_id", FieldErrorCode.REQUIRED))
        if missing:
            raise tender_error(TenderError.OFFER_MISSING, missing)
        if tender.quotation_id is None:
            return None
        offered = await sales.offered(self.session, self.desk.organization_id, tender.quotation_id)
        if offered is None or offered.status not in _HANDED_OVER:
            raise tender_error(TenderError.OFFER_UNAPPROVED)
        return offered.revision_no
