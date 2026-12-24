"""Opportunities (D-122): opening them, changing them, and moving them through the pipeline.

Every move is kept with who made it and when. One that is won or lost changes no more, unless it is
moved back to an open stage.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, Final

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.crm import permissions
from app.modules.crm.enums import StageOutcome
from app.modules.crm.events import OPPORTUNITY_ASSIGNED
from app.modules.crm.models import (
    OPPORTUNITY,
    Customer,
    Lead,
    LeadSource,
    LostReason,
    Opportunity,
    OpportunityStageChange,
    PipelineStage,
)
from app.modules.crm.schemas.opportunities import (
    OpportunityCreate,
    OpportunityMove,
    OpportunityUpdate,
)
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.assignment import check_new_owner, owner_for, tell_owner
from app.modules.crm.services.documents import refuse_with_documents
from app.modules.crm.services.numbers import OPPORTUNITY_NUMBERS, next_number
from app.modules.crm.services.references import (
    check_choice,
    check_contact,
    check_value,
    chosen_customer,
    invalid,
)
from app.modules.crm.services.stages import opening_stage, stage_in_use
from app.shared.repositories.records import RecordRepository
from app.shared.services.currencies import check_currency
from app.shared.services.integrity import delete_unreferenced
from app.shared.services.records import apply, merged

FROM_LEAD: Final = ("source_id", "estimated_value", "currency_code")


class OpportunityService:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.steps = RecordRepository(desk.session, OpportunityStageChange, desk.organization_id)

    async def create(self, payload: OpportunityCreate) -> Opportunity:
        customer = await chosen_customer(self.desk, payload.customer_id)
        opportunity = await self.add(payload, customer)
        return await self._committed(opportunity.id)

    async def add(
        self, payload: OpportunityCreate, customer: Customer, lead: Lead | None = None
    ) -> Opportunity:
        """In the caller's transaction, with the customer locked. What the lead says stays as it
        is, such as a source that is out of use by now."""
        values = payload.model_dump(exclude={"customer_id", "stage_id"})
        values["owner_user_id"] = await owner_for(
            self.desk, permissions.CREATE, payload.owner_user_id
        )
        check_value(values)
        await self._check_references(customer.id, values)
        if lead is not None:
            values |= {name: _of(lead, name) for name in FROM_LEAD} | {"lead_id": lead.id}
        stage = await opening_stage(self.session, self.organization_id, payload.stage_id)
        if values["probability"] is None:
            values["probability"] = stage.probability
        opportunity = Opportunity(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_number(self.session, OPPORTUNITY_NUMBERS, self.organization_id),
            customer_id=customer.id,
            stage_id=stage.id,
            outcome=stage.outcome,
            **values,
        )
        self.session.add(opportunity)
        await self.session.flush()
        self._keep_step(opportunity, None)
        await tell_owner(self.desk, OPPORTUNITY_ASSIGNED, opportunity)
        return opportunity

    async def update(self, opportunity_id: uuid.UUID, payload: OpportunityUpdate) -> Opportunity:
        opportunity = await self.desk.opportunities.to_change(
            opportunity_id, permissions.UPDATE, payload.version
        )
        if opportunity.outcome != StageOutcome.OPEN:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        changes = payload.changes()
        check_value(merged(opportunity, changes, "estimated_value", "currency_code"))
        handed_over = await check_new_owner(self.desk, permissions.UPDATE, opportunity, changes)
        new = {name: value for name, value in changes.items() if value != _of(opportunity, name)}
        await self._check_references(opportunity.customer_id, new)
        apply(opportunity, changes)
        if handed_over:
            await tell_owner(self.desk, OPPORTUNITY_ASSIGNED, opportunity)
        return await self._committed(opportunity_id)

    async def move(self, opportunity_id: uuid.UUID, payload: OpportunityMove) -> Opportunity:
        opportunity = await self.desk.opportunities.to_change(
            opportunity_id, permissions.UPDATE, payload.version
        )
        if payload.stage_id == opportunity.stage_id:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        stage = await stage_in_use(self.session, self.organization_id, payload.stage_id)
        await self._check_reason(stage, payload.lost_reason_id)
        was_at, was = opportunity.stage_id, opportunity.outcome
        opportunity.stage_id = stage.id
        opportunity.outcome = stage.outcome
        opportunity.probability = stage.probability
        opportunity.lost_reason_id = payload.lost_reason_id
        if stage.outcome == StageOutcome.OPEN:
            opportunity.closed_at = None
        elif was == StageOutcome.OPEN:
            opportunity.closed_at = datetime.now(UTC)
        self._keep_step(opportunity, was_at, payload.note)
        return await self._committed(opportunity_id)

    async def delete(self, opportunity_id: uuid.UUID) -> None:
        """One entered by mistake, with its steps: `409` once anything else names it, or
        documents are linked to it."""
        opportunity = await self.desk.opportunities.to_change(opportunity_id, permissions.DELETE)
        await refuse_with_documents(self.session, opportunity, OPPORTUNITY)
        await delete_unreferenced(self.session, opportunity)
        await self.session.commit()

    async def history(self, opportunity_id: uuid.UUID) -> Sequence[OpportunityStageChange]:
        """The last step first."""
        await self.desk.opportunities.to_read(opportunity_id)
        step = OpportunityStageChange
        return await self.steps.all(
            step.opportunity_id == opportunity_id, order_by=(step.created_at.desc(), step.id.desc())
        )

    def _keep_step(
        self, opportunity: Opportunity, was_at: uuid.UUID | None, note: str | None = None
    ) -> None:
        self.session.add(
            OpportunityStageChange(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                opportunity_id=opportunity.id,
                from_stage_id=was_at,
                to_stage_id=opportunity.stage_id,
                note=note,
            )
        )

    async def _check_reason(self, stage: PipelineStage, reason_id: uuid.UUID | None) -> None:
        lost = stage.outcome == StageOutcome.LOST
        if lost and reason_id is None:
            raise invalid("lost_reason_id", FieldErrorCode.REQUIRED)
        if not lost and reason_id is not None:
            raise invalid("lost_reason_id", FieldErrorCode.INVALID_CHOICE)
        await check_choice(
            self.session, self.organization_id, LostReason, "lost_reason_id", reason_id
        )

    async def _check_references(self, customer_id: uuid.UUID, values: dict[str, Any]) -> None:
        source_id = values.get("source_id")
        await check_contact(self.desk, customer_id, values.get("contact_id"))
        await check_choice(self.session, self.organization_id, LeadSource, "source_id", source_id)
        await check_currency(self.session, values.get("currency_code"))

    async def _committed(self, opportunity_id: uuid.UUID) -> Opportunity:
        await self.session.commit()
        return await self.desk.opportunities.to_read(opportunity_id)


def _of(record: Opportunity | Lead, name: str) -> Any:
    return getattr(record, name)
