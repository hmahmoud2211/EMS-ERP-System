"""Leads (D-122): entering and following them up. `qualification.py` makes customers of them."""

import uuid
from typing import Any

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.crm import permissions
from app.modules.crm.enums import LEAD_LIFECYCLE, OPEN_LEADS, LeadStatus
from app.modules.crm.events import LEAD_ASSIGNED
from app.modules.crm.models import Lead, LeadSource
from app.modules.crm.schemas.leads import LeadCreate, LeadUpdate
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.assignment import check_new_owner, owner_for, tell_owner
from app.modules.crm.services.numbers import LEAD_NUMBERS, next_number
from app.modules.crm.services.references import (
    check_choice,
    check_value,
    chosen_customer,
)
from app.shared.services.currencies import check_currency
from app.shared.services.integrity import delete_unreferenced
from app.shared.services.records import apply, merged
from app.shared.services.versioning import ensure_version

WHO = ("company_name", "contact_name", "customer_id")
VALUE = ("estimated_value", "currency_code")


class LeadService:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id

    async def create(self, payload: LeadCreate) -> Lead:
        values = payload.model_dump()
        values["owner_user_id"] = await owner_for(
            self.desk, permissions.CREATE, payload.owner_user_id
        )
        self._check_whole(values)
        await self._check_references(values)
        lead = Lead(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_number(self.session, LEAD_NUMBERS, self.organization_id),
            status=LeadStatus.NEW,
            **values,
        )
        self.session.add(lead)
        await tell_owner(self.desk, LEAD_ASSIGNED, lead)
        return await self._committed(lead.id)

    async def update(self, lead_id: uuid.UUID, payload: LeadUpdate) -> Lead:
        lead = await self.desk.leads.to_change(lead_id, permissions.UPDATE, payload.version)
        if lead.status not in OPEN_LEADS:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        changes = payload.changes()
        self._check_whole(merged(lead, changes, *WHO, *VALUE))
        handed_over = await check_new_owner(self.desk, permissions.UPDATE, lead, changes)
        await self._check_references(
            {name: value for name, value in changes.items() if value != getattr(lead, name)}
        )
        apply(lead, changes)
        if handed_over:
            await tell_owner(self.desk, LEAD_ASSIGNED, lead)
        return await self._committed(lead_id)

    async def act(
        self, lead_id: uuid.UUID, action: str, version: int, reason: str | None = None
    ) -> Lead:
        """`contact`, `disqualify`, or `reopen`."""
        lead = await self.desk.leads.to_change(lead_id, permissions.UPDATE)
        ensure_version(lead.version, version)
        lead.status = LEAD_LIFECYCLE.target(action, lead.status)
        lead.disqualified_reason = reason
        return await self._committed(lead_id)

    async def delete(self, lead_id: uuid.UUID) -> None:
        """One entered by mistake: `409` once an opportunity or an activity names it."""
        lead = await self.desk.leads.to_change(lead_id, permissions.DELETE)
        await delete_unreferenced(self.session, lead)
        await self.session.commit()

    def _check_whole(self, values: dict[str, Any]) -> None:
        check_value(values)
        if all(values[name] is None for name in WHO):
            params = {"any_of": list(WHO)}
            details = [field_detail(name, FieldErrorCode.REQUIRED, params) for name in WHO[:2]]
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)

    async def _check_references(self, values: dict[str, Any]) -> None:
        source_id = values.get("source_id")
        await check_choice(self.session, self.organization_id, LeadSource, "source_id", source_id)
        await check_currency(self.session, values.get("currency_code"))
        if values.get("customer_id") is not None:
            await chosen_customer(self.desk, values["customer_id"])

    async def _committed(self, lead_id: uuid.UUID) -> Lead:
        await self.session.commit()
        return await self.desk.leads.to_read(lead_id)
