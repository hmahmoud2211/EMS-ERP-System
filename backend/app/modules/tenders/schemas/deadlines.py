"""Schemas for a tender's deadlines (D-129). The submission deadline is the tender's own: it moves
with the tender's `submission_due_at`, and isn't deleted."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import AwareDatetime, Field

from app.modules.tenders.enums import DeadlineKind, TenderKind, TenderStatus
from app.modules.tenders.models.tenders import REMINDER_MINUTES
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name

type DeadlineReminder = Annotated[int, Field(ge=REMINDER_MINUTES[0], le=REMINDER_MINUTES[1])]


class DeadlineCreate(RequestSchema):
    kind: DeadlineKind = Field(description="Any but `submission`, which the tender has already")
    title: Name | None = Field(default=None, description="Needed for `other`")
    due_at: AwareDatetime
    remind_minutes_before: DeadlineReminder | None = None


class DeadlineUpdate(UpdateSchema):
    """The submission deadline keeps its kind."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"kind", "due_at"})

    kind: DeadlineKind | None = None
    title: Name | None = None
    due_at: AwareDatetime | None = None
    remind_minutes_before: DeadlineReminder | None = None


class DeadlineRead(ResponseSchema):
    id: uuid.UUID
    kind: DeadlineKind
    title: str | None
    due_at: datetime
    remind_minutes_before: int | None
    version: int


class TenderBrief(ResponseSchema):
    id: uuid.UUID
    number: str
    kind: TenderKind
    title: str
    status: TenderStatus


class UpcomingDeadline(DeadlineRead):
    """In the list of every tender's deadlines."""

    tender: TenderBrief
