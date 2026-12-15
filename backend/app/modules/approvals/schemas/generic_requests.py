"""Schemas for generic requests (D-026, D-090).

`values` maps each field's key to its value, as `services/field_values.py` describes. A request
keeps the form version it was created under: `form` is that version.
"""

import uuid
from datetime import datetime
from typing import Any, Final

from pydantic import Field

from app.modules.approvals.enums import InstanceStatus, RequestStatus
from app.modules.approvals.models import COMMENT_MAX_LENGTH
from app.modules.approvals.schemas.forms import MAX_FIELDS, FormSection
from app.modules.approvals.schemas.request_types import RequestTypeSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.files import FileRead
from app.shared.schemas.money import Money

VALUES_EXAMPLE: Final = {"destination": "Alexandria", "trip_type": "domestic"}
Values = dict[str, Any]  # A plain alias: the contract inlines it.


class GenericRequestCreate(RequestSchema):
    """A draft of an available request type. Its values may be partial until it is submitted."""

    request_type_id: uuid.UUID
    values: Values = Field(default_factory=dict, max_length=MAX_FIELDS, examples=[VALUES_EXAMPLE])


class GenericRequestUpdate(UpdateSchema):
    """Replaces the values of a draft or returned request."""

    values: Values = Field(max_length=MAX_FIELDS, examples=[VALUES_EXAMPLE])


class GenericRequestCancel(ActionRequest):
    comment: str | None = Field(default=None, min_length=1, max_length=COMMENT_MAX_LENGTH)


class ValueName(ResponseSchema):
    name_en: str | None
    name_ar: str | None


class RequestForm(ResponseSchema):
    id: uuid.UUID
    version_no: int
    sections: list[FormSection]


class ApprovalStateRead(ResponseSchema):
    workflow_instance_id: uuid.UUID
    status: InstanceStatus
    current_step_order: int | None
    submitted_at: datetime
    completed_at: datetime | None


class GenericRequestListItem(ResponseSchema):
    id: uuid.UUID
    number: str | None
    request_type: RequestTypeSummary
    status: RequestStatus
    amount: Money | None
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class GenericRequestDetail(ResponseSchema):
    """What an approver or an overseer sees of a generic request beside its approval."""

    id: uuid.UUID
    number: str | None
    request_type: RequestTypeSummary
    values: Values
    form: RequestForm
    # The people and departments its values choose, by id.
    names: dict[uuid.UUID, ValueName]
    files: list[FileRead]


class GenericRequestRead(GenericRequestListItem):
    values: Values
    form: RequestForm
    # The people and departments its values choose, by id.
    names: dict[uuid.UUID, ValueName]
    # What its `file` fields hold.
    files: list[FileRead]
    # Its latest approval: none before the first submission.
    approval: ApprovalStateRead | None
    version: int
