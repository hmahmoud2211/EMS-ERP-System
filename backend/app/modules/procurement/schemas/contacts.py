"""Schemas for the people to talk to at a supplier (D-166)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Email, Name, Phone, ShortText


class SupplierContactCreate(RequestSchema):
    name: Name
    job_title: ShortText | None = None
    email: Email | None = None
    phone: Phone | None = None
    mobile: Phone | None = None
    is_primary: bool = Field(default=False, description="In place of whoever was")


class SupplierContactUpdate(UpdateSchema):
    """`active: false` for somebody who has left, who then isn't the primary contact either."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "is_primary", "active"})

    name: Name | None = None
    job_title: ShortText | None = None
    email: Email | None = None
    phone: Phone | None = None
    mobile: Phone | None = None
    is_primary: bool | None = None
    active: bool | None = None


class SupplierContactRead(ResponseSchema):
    id: uuid.UUID
    name: str
    job_title: str | None
    email: str | None
    phone: str | None
    mobile: str | None
    is_primary: bool
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime


class SupplierContactList(ResponseSchema):
    items: list[SupplierContactRead]
