"""Who sees and changes requests for quotation (D-168).

Whoever sees a purchase request sees what became of it, without the prices. Changing one, and
everything about a quotation, needs an organization-wide grant. A change locks the purchase request
first and then the request for quotation, so quotations and a selection wait for each other.
"""

import uuid

from sqlalchemy import ColumnElement, select

from app.core.permissions import AccessContext
from app.modules.procurement import permissions
from app.modules.procurement.enums import PurchaseRequestStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    PurchaseRequest,
    Rfq,
    RfqLine,
    RfqSupplier,
    SupplierQuotation,
    SupplierQuotationLine,
    SupplierSelection,
)
from app.modules.procurement.repositories.suppliers import SupplierRepository
from app.modules.procurement.services.request_desk import RequestDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found, organization_wide_scope
from app.shared.services.versioning import ensure_version


class RfqDesk:
    def __init__(self, requests: RequestDesk) -> None:
        self.requests = requests
        self.session = requests.session
        self.caller = requests.caller
        self.organization_id = requests.organization_id
        self.user_id = requests.user_id
        self.rfqs = RecordRepository(self.session, Rfq, self.organization_id)
        self.lines = RecordRepository(self.session, RfqLine, self.organization_id)
        self.asked = RecordRepository(self.session, RfqSupplier, self.organization_id)
        self.quotations = RecordRepository(self.session, SupplierQuotation, self.organization_id)
        self.quoted = RecordRepository(self.session, SupplierQuotationLine, self.organization_id)
        self.selections = RecordRepository(self.session, SupplierSelection, self.organization_id)
        self.suppliers = SupplierRepository(self.session, self.organization_id)

    async def reached(self) -> ColumnElement[bool]:
        """Those for the purchase requests that the caller's grant reaches."""
        requests = select(PurchaseRequest.id).where(
            PurchaseRequest.organization_id == self.organization_id,
            await self.requests.reached(permissions.VIEW),
        )
        return Rfq.purchase_request_id.in_(requests)

    async def page(self, query: ListQuery) -> Page[Rfq]:
        return await paginate(self.session, self.rfqs.scoped(await self.reached()), query)

    async def seen(self, rfq_id: uuid.UUID) -> Rfq | None:
        return await self.rfqs.one(Rfq.id == rfq_id, await self.reached())

    async def to_change(self, rfq_id: uuid.UUID, version: int | None = None) -> Rfq:
        """Locked, with its purchase request. The router checked the grant itself."""
        rfq = found(await self.rfqs.get(rfq_id))
        await self.requests.requests.get(rfq.purchase_request_id, lock=True)
        rfq = found(await self.rfqs.get(rfq_id, lock=True))
        if version is not None:
            ensure_version(rfq.version, version)
        return rfq

    async def check_still_wanted(self, rfq: Rfq) -> None:
        request = found(await self.requests.requests.get(rfq.purchase_request_id))
        ensure_approved(request)

    async def asked_of(self, rfq_id: uuid.UUID) -> list[RfqSupplier]:
        """In the order they were asked."""
        return list(await self.asked.all(RfqSupplier.rfq_id == rfq_id, order_by=(RfqSupplier.id,)))

    async def quotations_of(self, rfq_id: uuid.UUID) -> list[SupplierQuotation]:
        return list(
            await self.quotations.all(
                SupplierQuotation.rfq_id == rfq_id, order_by=(SupplierQuotation.id,)
            )
        )

    async def committed(self, rfq: Rfq) -> Rfq:
        await self.session.commit()
        await self.session.refresh(rfq)
        return rfq


def ensure_approved(request: PurchaseRequest) -> None:
    if request.status != PurchaseRequestStatus.APPROVED:
        raise procurement_error(ProcurementError.REQUEST_NOT_APPROVED)


def for_the_organization(desk: RfqDesk, access: AccessContext) -> RfqDesk:
    """A narrower grant than the organization's changes none, and reads no price."""
    organization_wide_scope(access)
    return desk
