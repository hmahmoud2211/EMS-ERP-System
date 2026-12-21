"""What the module tells whom (D-091, D-129): the person who was put in charge of a tender by
somebody else, and its owner before one of its deadlines.

The app's texts name the tender, which its recipient may see there; email and push don't. A notice
that is out of date by the time it is dispatched tells nobody.
"""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tenders.enums import PENDING, DeadlineKind, TenderStatus
from app.modules.tenders.events import DEADLINE_DUE, TENDER_ASSIGNED, DeadlineDue, TenderAssigned
from app.modules.tenders.models import TENDER, Tender, TenderDeadline
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType, Priority
from app.shared.services.outbox import Event


def _name(tender: Tender) -> str:
    return f"{tender.number} · {tender.title}"


async def assigned(
    session: AsyncSession, event: Event[TenderAssigned]
) -> NotificationMessage | None:
    if event.organization_id is None:
        return None
    tender = await RecordRepository(session, Tender, event.organization_id).get(
        event.payload.tender_id
    )
    if tender is None or tender.owner_user_id != event.payload.user_id:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({event.payload.user_id}),
        entity_type=TENDER,
        entity_id=tender.id,
        params={"name": _name(tender)},
    )


async def due(session: AsyncSession, event: Event[DeadlineDue]) -> NotificationMessage | None:
    """Nobody, once the deadline moved or the tender no longer waits for it."""
    if event.organization_id is None:
        return None
    deadline = await RecordRepository(session, TenderDeadline, event.organization_id).get(
        event.payload.deadline_id
    )
    if deadline is None or deadline.due_at != event.payload.due_at:
        return None
    tender = await RecordRepository(session, Tender, event.organization_id).get(deadline.tender_id)
    if tender is None or tender.status not in PENDING:
        return None
    if deadline.kind == DeadlineKind.SUBMISSION and tender.status != TenderStatus.OPEN:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({tender.owner_user_id}),
        entity_type=TENDER,
        entity_id=tender.id,
        params={"name": _name(tender)},
    )


NOTIFICATION_TYPES: Final = (
    NotificationType("tenders.tender_assigned", TENDER_ASSIGNED, assigned, "/tenders/{id}"),
    NotificationType(
        "tenders.deadline_due",
        DEADLINE_DUE,
        due,
        "/tenders/{id}",
        Priority.HIGH,
        email=False,  # It would arrive too late to be of use.
    ),
)
