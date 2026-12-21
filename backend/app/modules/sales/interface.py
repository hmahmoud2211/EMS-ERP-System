"""Public interface of `sales`, the only part other modules may import (ARCHITECTURE §6.2).

A tender's commercial offer is a quotation to its issuer (D-129):

- `check_offer`: one the caller sees, of that customer, or `422` naming `quotation_id`;
- `offered`: where one stands, whoever's, for the tender handed in with it;
- `offers`: how those the caller sees show on others' records, with their current total.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Caller
from app.modules.sales import permissions
from app.modules.sales.enums import RevisionStatus
from app.modules.sales.models import Quotation
from app.modules.sales.schemas.offers import QuotationOffer
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.revisions import Revisions
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import Money

__all__ = ["Offered", "QuotationOffer", "RevisionStatus", "check_offer", "offered", "offers"]


@dataclass(frozen=True)
class Offered:
    customer_id: uuid.UUID
    revision_no: int
    status: RevisionStatus


async def check_offer(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    customer_id: uuid.UUID,
    quotation_id: uuid.UUID,
) -> None:
    desk = SalesDesk(session, registry, caller)
    quotation = await desk.quotations.one(
        Quotation.id == quotation_id, await desk.owned(permissions.VIEW)
    )
    if quotation is None or quotation.customer_id != customer_id:
        detail = field_detail("quotation_id", FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


async def offered(
    session: AsyncSession, organization_id: uuid.UUID, quotation_id: uuid.UUID
) -> Offered | None:
    quotation = await RecordRepository(session, Quotation, organization_id).get(quotation_id)
    if quotation is None:
        return None
    return Offered(quotation.customer_id, quotation.revision_no, RevisionStatus(quotation.status))


async def offers(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    quotation_ids: Iterable[uuid.UUID | None],
) -> dict[uuid.UUID, QuotationOffer]:
    """Two queries, whatever their number."""
    wanted = {each for each in quotation_ids if each is not None}
    if not wanted:
        return {}
    desk = SalesDesk(session, registry, caller)
    quotations = await desk.quotations.all(
        Quotation.id.in_(wanted), await desk.owned(permissions.VIEW)
    )
    currents = await Revisions(session, caller.organization_id).currents(quotations)
    return {
        each.id: QuotationOffer(
            id=each.id,
            number=each.number,
            title=each.title,
            status=RevisionStatus(each.status),
            revision_no=each.revision_no,
            total=Money(amount=currents[each.id].total, currency=currents[each.id].currency_code),
        )
        for each in quotations
    }
