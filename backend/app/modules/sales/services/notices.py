"""What the module tells whom (D-091, D-126): the person who was put in charge of a quotation by
somebody else. Its approvers and the outcome of its approval are the engine's to tell.

The app's text names the quotation, which its recipient may see there; email and push don't. A
notice of a quotation handed on again by the time it is dispatched tells nobody.
"""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sales.events import QUOTATION_ASSIGNED, QuotationAssigned
from app.modules.sales.models import QUOTATION, Quotation
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event


async def assigned(
    session: AsyncSession, event: Event[QuotationAssigned]
) -> NotificationMessage | None:
    if event.organization_id is None:
        return None
    quotations = RecordRepository(session, Quotation, event.organization_id)
    quotation = await quotations.get(event.payload.quotation_id)
    if quotation is None or quotation.owner_user_id != event.payload.user_id:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({event.payload.user_id}),
        entity_type=QUOTATION,
        entity_id=quotation.id,
        params={"name": f"{quotation.number} · {quotation.title}"},
    )


NOTIFICATION_TYPES: Final = (
    NotificationType(
        "sales.quotation_assigned", QUOTATION_ASSIGNED, assigned, "/sales/quotations/{id}"
    ),
)
