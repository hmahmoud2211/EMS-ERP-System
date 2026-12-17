"""Schemas for calls, meetings, and follow-ups (D-122)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import AwareDatetime, Field

from app.modules.crm.enums import ActivityKind, ActivityStatus
from app.modules.crm.models.activities import REMINDER_MINUTES
from app.modules.crm.schemas.contacts import ContactSummary
from app.modules.crm.schemas.customers import CustomerSummary, Notes
from app.modules.crm.schemas.leads import LeadSummary
from app.modules.crm.schemas.opportunities import OpportunitySummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name

type Reminder = Annotated[int, Field(ge=REMINDER_MINUTES[0], le=REMINDER_MINUTES[1])]


class _Details(RequestSchema):
    contact_id: uuid.UUID | None = Field(default=None, description="One of the customer's")
    notes: Notes | None = None
    result: Notes | None = Field(default=None, description="What came of it")
    remind_minutes_before: Reminder | None = None


class ActivityCreate(_Details):
    """With a lead, a customer, or an opportunity, whose customer it is then with too."""

    kind: ActivityKind
    subject: Name
    scheduled_at: AwareDatetime = Field(description="When it is planned, or when it was")
    done: bool = Field(default=False, description="For one that took place already")
    owner_user_id: uuid.UUID | None = Field(
        default=None, description="Who does it. By default the caller"
    )
    customer_id: uuid.UUID | None = None
    lead_id: uuid.UUID | None = None
    opportunity_id: uuid.UUID | None = None


class ActivityUpdate(_Details, UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"kind", "subject", "scheduled_at", "owner_user_id"}
    )

    kind: ActivityKind | None = None
    subject: Name | None = None
    scheduled_at: AwareDatetime | None = None
    owner_user_id: uuid.UUID | None = None


class ActivityComplete(ActionRequest):
    result: Notes | None = Field(default=None, description="Left out, what was written stays")


class ActivityRead(ResponseSchema):
    id: uuid.UUID
    kind: ActivityKind
    subject: str
    status: ActivityStatus
    scheduled_at: datetime
    done_at: datetime | None
    owner: UserSummary | None
    customer: CustomerSummary | None
    contact: ContactSummary | None
    lead: LeadSummary | None
    opportunity: OpportunitySummary | None
    notes: str | None
    result: str | None
    remind_minutes_before: int | None
    # Whether the caller's permissions cover this one.
    can_change: bool
    version: int
    created_by: UserSummary | None
    created_at: datetime
    updated_at: datetime
