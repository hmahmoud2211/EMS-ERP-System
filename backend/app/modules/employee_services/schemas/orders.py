"""Schemas for what departments do for employees on request (D-111)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import GenericRequestDetail
from app.modules.employee_services.enums import OrderStatus
from app.modules.employee_services.models.orders import NOTE_MAX_LENGTH
from app.modules.employee_services.schemas.catalogue import EmployeeServiceSummary
from app.modules.organizations.interface import DepartmentSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, ResponseSchema
from app.shared.schemas.files import FileRead, PaperIds

type OrderNote = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTE_MAX_LENGTH)
]


class OrderComplete(ActionRequest):
    note: OrderNote | None = None
    file_ids: PaperIds = Field(
        default_factory=list, description="The caller's uploads for `employee_services.result`"
    )


class OrderDecline(ActionRequest):
    note: OrderNote


class _Order(ResponseSchema):
    id: uuid.UUID
    number: str
    generic_request_id: uuid.UUID
    service: EmployeeServiceSummary
    department: DepartmentSummary
    status: OrderStatus
    # Who does it, or did.
    assignee: UserSummary | None
    due_on: date | None
    closed_at: datetime | None
    version: int
    # When the request was approved.
    created_at: datetime
    updated_at: datetime


class OrderListItem(_Order):
    requester: UserSummary | None


class OwnOrderRead(_Order):
    note: str | None
    files: list[FileRead]


class OrderRead(OrderListItem):
    note: str | None
    files: list[FileRead]
    request: GenericRequestDetail
    # Whether the caller may do it: never what they asked for themselves.
    can_fulfil: bool
