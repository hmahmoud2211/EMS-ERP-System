"""Schemas for the kinds of leave (D-107)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.leave.enums import DayCount
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class LeaveTypeCreate(RequestSchema):
    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    is_paid: bool = Field(default=True, description="For payroll, which decides what it means")
    has_balance: bool = Field(
        default=True,
        description="Its policies give days, and leave is taken off them. It can't be changed",
    )
    also_deducts_from_id: uuid.UUID | None = Field(
        default=None,
        description="A type with a balance of its own, which every leave of this one is taken off"
        " as well. It can't be changed",
    )
    day_count: DayCount = Field(
        default=DayCount.WORKING_DAYS,
        description="Whether days off and holidays within a leave count. It can't be changed",
    )
    allows_half_days: bool = False


class LeaveTypeUpdate(UpdateSchema):
    """How it counts stays as it is: another way of counting is another type."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"code", "is_paid", "allows_half_days"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    is_paid: bool | None = None
    allows_half_days: bool | None = None


class LeaveTypeSummary(ResponseSchema):
    """A type as other records show it."""

    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class LeaveTypeRead(LeaveTypeSummary):
    is_paid: bool
    has_balance: bool
    also_deducts_from_id: uuid.UUID | None
    day_count: DayCount
    allows_half_days: bool
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime
