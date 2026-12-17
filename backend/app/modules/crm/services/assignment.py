"""Who is in charge of a record, and telling them when somebody else says so (D-122)."""

import uuid
from typing import Any

from app.modules.crm.events import RecordAssigned
from app.modules.crm.models import CrmActivity, Customer, Lead, Opportunity
from app.modules.crm.services.access import CrmDesk
from app.shared.services.outbox import EventType, emit


async def owner_for(desk: CrmDesk, permission: str, chosen: uuid.UUID | None) -> uuid.UUID:
    """Of a new record: the caller, or somebody whose records they may change."""
    owner = chosen or desk.user_id
    await desk.check_owner(permission, owner)
    return owner


async def check_new_owner(
    desk: CrmDesk,
    permission: str,
    record: Customer | Lead | Opportunity | CrmActivity,
    changes: dict[str, Any],
) -> bool:
    """Whether the changes put somebody else in charge, who must be somebody that can be."""
    owner = changes.get("owner_user_id", record.owner_user_id)
    if owner == record.owner_user_id:
        return False
    await desk.check_owner(permission, owner)
    return True


async def tell_owner(
    desk: CrmDesk,
    event_type: EventType[RecordAssigned],
    record: Customer | Lead | Opportunity | CrmActivity,
) -> None:
    """Nobody is told what they did themselves."""
    if record.owner_user_id == desk.user_id:
        return
    await emit(
        desk.session,
        event_type,
        RecordAssigned(record_id=record.id, user_id=record.owner_user_id),
        aggregate_id=record.id,
        organization_id=desk.organization_id,
    )
