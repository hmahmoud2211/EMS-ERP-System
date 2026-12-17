"""Calls, meetings, and follow-ups (D-122): planning them, writing down what took place, and what
came of it."""

import uuid
from datetime import UTC, datetime
from typing import Any

from app.core.exceptions import FieldErrorCode
from app.modules.crm import permissions
from app.modules.crm.enums import ActivityKind, ActivityStatus
from app.modules.crm.events import ACTIVITY_ASSIGNED
from app.modules.crm.models import CrmActivity
from app.modules.crm.schemas.activities import ActivityComplete, ActivityCreate, ActivityUpdate
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.assignment import check_new_owner, owner_for, tell_owner
from app.modules.crm.services.references import check_contact, invalid
from app.shared.services.records import apply, change_status

WITH = ("opportunity_id", "customer_id", "lead_id")


class ActivityService:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: ActivityCreate) -> CrmActivity:
        values = payload.model_dump(exclude={"done"})
        values["owner_user_id"] = await owner_for(
            self.desk, permissions.ACTIVITIES_MANAGE, payload.owner_user_id
        )
        values |= await self._with_whom(payload)
        await check_contact(self.desk, values["customer_id"], payload.contact_id)
        # A note is about what is known already.
        done = payload.done or payload.kind is ActivityKind.NOTE
        if done:
            self._check_past(payload.scheduled_at)
        activity = CrmActivity(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            status=ActivityStatus.DONE if done else ActivityStatus.PLANNED,
            done_at=datetime.now(UTC) if done else None,
            **values,
        )
        self.session.add(activity)
        await tell_owner(self.desk, ACTIVITY_ASSIGNED, activity)
        return await self._committed(activity.id)

    async def update(self, activity_id: uuid.UUID, payload: ActivityUpdate) -> CrmActivity:
        activity = await self._to_change(activity_id, payload.version)
        changes = payload.changes()
        handed_over = await check_new_owner(
            self.desk, permissions.ACTIVITIES_MANAGE, activity, changes
        )
        if changes.get("contact_id", activity.contact_id) != activity.contact_id:
            await check_contact(self.desk, activity.customer_id, changes["contact_id"])
        if activity.status == ActivityStatus.DONE:
            self._check_past(changes.get("scheduled_at", activity.scheduled_at))
        apply(activity, changes)
        if handed_over:
            await tell_owner(self.desk, ACTIVITY_ASSIGNED, activity)
        return await self._committed(activity_id)

    async def complete(self, activity_id: uuid.UUID, payload: ActivityComplete) -> CrmActivity:
        activity = await self._to_change(activity_id)
        change_status(activity, ActivityStatus.DONE, payload.version)
        activity.done_at = datetime.now(UTC)
        if payload.result is not None:
            activity.result = payload.result
        return await self._committed(activity_id)

    async def reopen(self, activity_id: uuid.UUID, version: int) -> CrmActivity:
        """It didn't take place after all. What was written about it stays."""
        activity = await self._to_change(activity_id)
        change_status(activity, ActivityStatus.PLANNED, version)
        activity.done_at = None
        return await self._committed(activity_id)

    async def delete(self, activity_id: uuid.UUID) -> None:
        await self.session.delete(await self._to_change(activity_id))
        await self.session.commit()

    async def _to_change(self, activity_id: uuid.UUID, version: int | None = None) -> CrmActivity:
        permission = permissions.ACTIVITIES_MANAGE
        return await self.desk.activities.to_change(activity_id, permission, version)

    async def _with_whom(self, payload: ActivityCreate) -> dict[str, Any]:
        """What it is about, which the caller must see. An opportunity's is its customer's too, and
        so is one of a lead that is a customer."""
        given = [name for name in WITH if getattr(payload, name) is not None]
        if len(given) != 1:
            # None of them, or more than one.
            code = FieldErrorCode.INVALID_REFERENCE if given else FieldErrorCode.REQUIRED
            raise invalid(given[1] if given else "customer_id", code)
        if payload.opportunity_id is not None:
            opportunity = await self.desk.opportunities.seen(payload.opportunity_id)
            if opportunity is None:
                raise invalid("opportunity_id")
            return {"customer_id": opportunity.customer_id, "lead_id": opportunity.lead_id}
        if payload.lead_id is not None:
            lead = await self.desk.leads.seen(payload.lead_id)
            if lead is None:
                raise invalid("lead_id")
            return {"customer_id": lead.customer_id}
        if await self.desk.customers.seen(payload.customer_id) is None:
            raise invalid("customer_id")
        return {}

    def _check_past(self, scheduled_at: datetime) -> None:
        if scheduled_at > datetime.now(UTC):
            raise invalid("scheduled_at", FieldErrorCode.OUT_OF_RANGE)

    async def _committed(self, activity_id: uuid.UUID) -> CrmActivity:
        await self.session.commit()
        return await self.desk.activities.to_read(activity_id)
