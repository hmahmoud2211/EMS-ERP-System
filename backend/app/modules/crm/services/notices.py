"""What the module tells whom (D-091, D-122): the person who was put in charge of a record by
somebody else, and before a planned activity whoever does it.

The app's texts name the record, which its recipient may see there; email and push don't. A notice
that is out of date by the time it is dispatched, such as of a record handed on meanwhile, tells
nobody.
"""

from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.crm.enums import ActivityStatus
from app.modules.crm.events import (
    ACTIVITY_ASSIGNED,
    ACTIVITY_DUE,
    CUSTOMER_ASSIGNED,
    LEAD_ASSIGNED,
    OPPORTUNITY_ASSIGNED,
    ActivityDue,
    RecordAssigned,
)
from app.modules.crm.models import (
    ACTIVITY,
    CUSTOMER,
    LEAD,
    OPPORTUNITY,
    CrmActivity,
    Customer,
    Lead,
    Opportunity,
)
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import (
    Describe,
    NotificationMessage,
    NotificationType,
    Priority,
)
from app.shared.services.outbox import Event


def _name(record: Customer | Lead | Opportunity | CrmActivity) -> str:
    """A customer's in one of its languages: the text around it is in the recipient's."""
    match record:
        case Customer():
            return record.name_en or record.name_ar or record.number
        case Opportunity():
            return record.title
        case _:
            return record.subject


def _assigned(
    model: type[Customer] | type[Lead] | type[Opportunity] | type[CrmActivity], entity_type: str
) -> Describe[RecordAssigned]:
    async def describe(
        session: AsyncSession, event: Event[RecordAssigned]
    ) -> NotificationMessage | None:
        if event.organization_id is None:
            return None
        records: RecordRepository[Any] = RecordRepository(session, model, event.organization_id)
        record = await records.get(event.payload.record_id)
        if record is None or record.owner_user_id != event.payload.user_id:
            return None
        return NotificationMessage(
            recipient_user_ids=frozenset({event.payload.user_id}),
            entity_type=entity_type,
            entity_id=record.id,
            params={"name": _name(record)},
        )

    return describe


async def due(session: AsyncSession, event: Event[ActivityDue]) -> NotificationMessage | None:
    """Nobody, once the activity is done or has moved: its new time has a reminder of its own."""
    if event.organization_id is None:
        return None
    activities = RecordRepository(session, CrmActivity, event.organization_id)
    activity = await activities.get(event.payload.activity_id)
    if (
        activity is None
        or activity.status != ActivityStatus.PLANNED
        or activity.scheduled_at != event.payload.scheduled_at
    ):
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({activity.owner_user_id}),
        entity_type=ACTIVITY,
        entity_id=activity.id,
        params={"name": activity.subject},
    )


NOTIFICATION_TYPES: Final = (
    NotificationType(
        "crm.customer_assigned",
        CUSTOMER_ASSIGNED,
        _assigned(Customer, CUSTOMER),
        "/crm/customers/{id}",
    ),
    NotificationType("crm.lead_assigned", LEAD_ASSIGNED, _assigned(Lead, LEAD), "/crm/leads/{id}"),
    NotificationType(
        "crm.opportunity_assigned",
        OPPORTUNITY_ASSIGNED,
        _assigned(Opportunity, OPPORTUNITY),
        "/crm/opportunities/{id}",
    ),
    NotificationType(
        "crm.activity_assigned",
        ACTIVITY_ASSIGNED,
        _assigned(CrmActivity, ACTIVITY),
        "/crm/activities/{id}",
    ),
    NotificationType(
        "crm.activity_due",
        ACTIVITY_DUE,
        due,
        "/crm/activities/{id}",
        Priority.HIGH,
        email=False,  # It would arrive too late to be of use.
    ),
)
