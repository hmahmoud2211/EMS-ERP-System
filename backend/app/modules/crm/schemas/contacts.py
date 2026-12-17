"""Schemas for the people to talk to at a customer, and how satisfied it is (D-121)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.crm.models.customers import SCORE_RANGE
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day, Email, Name, Phone, ShortText

type Score = Annotated[
    int, Field(ge=SCORE_RANGE[0], le=SCORE_RANGE[1], description="5 is the most satisfied")
]
type Comment = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
]


class ContactCreate(RequestSchema):
    name: Name
    job_title: ShortText | None = None
    email: Email | None = None
    phone: Phone | None = None
    mobile: Phone | None = None
    is_primary: bool = Field(default=False, description="In place of whoever was")


class ContactUpdate(UpdateSchema):
    """`active: false` for somebody who has left, who then isn't the primary contact either."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "is_primary", "active"})

    name: Name | None = None
    job_title: ShortText | None = None
    email: Email | None = None
    phone: Phone | None = None
    mobile: Phone | None = None
    is_primary: bool | None = None
    active: bool | None = None


class ContactSummary(ResponseSchema):
    id: uuid.UUID
    name: str
    job_title: str | None
    email: str | None
    phone: str | None
    mobile: str | None


class ContactRead(ContactSummary):
    is_primary: bool
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime


class ContactList(ResponseSchema):
    items: list[ContactRead]


class RatingCreate(RequestSchema):
    score: Score
    rated_on: Day
    contact_id: uuid.UUID | None = Field(default=None, description="Who said so")
    comment: Comment | None = None


class RatingRead(ResponseSchema):
    id: uuid.UUID
    score: int
    rated_on: date
    contact: ContactSummary | None
    comment: str | None
    created_by: UserSummary | None
    created_at: datetime
