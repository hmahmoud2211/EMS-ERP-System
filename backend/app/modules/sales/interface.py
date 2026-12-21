"""Public interface of `sales`, the only part other modules may import (ARCHITECTURE §6.2).

A tender's commercial offer is a quotation to its issuer (D-129):

- `check_offer`: one the caller sees, of that customer, or `422` naming `quotation_id`;
- `offered`: where one stands, whoever's, for the tender handed in with it;
- `offers`: how those the caller sees show on others' records, with their current total.

A contract copies the revision it is made from once (D-130):

- `accepted`: a quotation the caller sees, whose current revision the customer accepted;
- `terms_of`: what a revision of one agreed to, whoever's, such as the one a tender handed in.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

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

__all__ = [
    "Agreed",
    "Offered",
    "QuotationOffer",
    "RevisionStatus",
    "Terms",
    "accepted",
    "check_offer",
    "offered",
    "offers",
    "terms_of",
]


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


@dataclass(frozen=True)
class Terms:
    """What a revision agreed to. `net` is before tax: the subtotal less the discount."""

    revision_no: int
    title: str
    currency_code: str
    net: Decimal
    tax_percent: Decimal | None
    cost_total: Decimal | None
    payment_terms: str | None


@dataclass(frozen=True)
class Agreed:
    quotation_id: uuid.UUID
    customer_id: uuid.UUID
    opportunity_id: uuid.UUID | None
    owner_user_id: uuid.UUID
    terms: Terms


async def accepted(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller, quotation_id: uuid.UUID
) -> Agreed | None:
    """None unless the caller's `sales.view` covers it and its current revision was accepted."""
    desk = SalesDesk(session, registry, caller)
    quotation = await desk.quotations.one(
        Quotation.id == quotation_id, await desk.owned(permissions.VIEW)
    )
    if quotation is None or quotation.status != RevisionStatus.ACCEPTED:
        return None
    terms = await terms_of(session, caller.organization_id, quotation.id, quotation.revision_no)
    if terms is None:
        return None
    return Agreed(
        quotation.id,
        quotation.customer_id,
        quotation.opportunity_id,
        quotation.owner_user_id,
        terms,
    )


async def terms_of(
    session: AsyncSession, organization_id: uuid.UUID, quotation_id: uuid.UUID, revision_no: int
) -> Terms | None:
    quotation = await RecordRepository(session, Quotation, organization_id).get(quotation_id)
    if quotation is None:
        return None
    revision = await Revisions(session, organization_id).numbered(quotation, revision_no)
    if revision is None:
        return None
    return Terms(
        revision_no=revision.revision_no,
        title=revision.title,
        currency_code=revision.currency_code,
        net=revision.subtotal - revision.discount_total,
        tax_percent=revision.tax_percent,
        cost_total=revision.cost_total,
        payment_terms=revision.payment_terms,
    )
