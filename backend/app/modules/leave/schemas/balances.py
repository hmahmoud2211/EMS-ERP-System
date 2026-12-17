"""Schemas for balances, the ledger they come from, and adjustments (D-107)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import Field

from app.modules.employees.interface import EmployeeSummary
from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models.types import DAYS_RANGE
from app.modules.leave.schemas.settings import LeaveYearRead
from app.modules.leave.schemas.shared import Days, Reason
from app.modules.leave.schemas.types import LeaveTypeRead, LeaveTypeSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day
from app.shared.schemas.money import DecimalText


class ExpiringDays(ResponseSchema):
    """What is left of the last leave year's days, and the first day it can't be used."""

    on: date
    days: Days


class BalanceFigures(ResponseSchema):
    """The ledger's entries, up to the end of the leave year. The first five make the balance."""

    carried_over: Days
    granted: Days
    adjusted: Days
    # Approved, also what is still to come this year.
    used: Days
    expired: Days
    balance: Days
    # Asked for and not decided yet, which isn't taken off the balance.
    pending: Days
    expiring: ExpiringDays | None


class LeaveTerms(ResponseSchema):
    """What the policy in force today asks of a leave."""

    # The first day it can begin, asked for today.
    earliest_start: date
    max_days_per_request: Days | None
    document_after_days: int | None


class LeaveBalance(ResponseSchema):
    leave_type: LeaveTypeRead
    # Null for a type without a balance.
    figures: BalanceFigures | None
    # Null while no policy says: it can't be asked for.
    terms: LeaveTerms | None


class LeaveBalances(ResponseSchema):
    """An employee's, of every type that a policy gives them, or that they have days of."""

    employee: EmployeeSummary
    year: LeaveYearRead
    balances: list[LeaveBalance]


class LeaveOfEntry(ResponseSchema):
    id: uuid.UUID
    number: str


class LeaveLedgerEntryRead(ResponseSchema):
    id: uuid.UUID
    employee: EmployeeSummary
    leave_type: LeaveTypeSummary
    kind: LeaveEntryKind
    effective_on: date
    days: Days
    leave_request: LeaveOfEntry | None
    # Of an adjustment.
    reason: str | None
    created_at: datetime


class LeaveAdjustmentCreate(RequestSchema):
    employee_id: uuid.UUID
    leave_type_id: uuid.UUID = Field(description="One with a balance")
    effective_on: Day = Field(description="Within the current leave year, today at the latest")
    days: Annotated[
        DecimalText,
        Field(
            ge=-DAYS_RANGE[1],
            le=DAYS_RANGE[1],
            decimal_places=2,
            description="Given with a plus, taken with a minus. Not 0",
        ),
    ]
    reason: Reason
