"""The approval of another module's record, as that module's responses show it (D-104)."""

import uuid
from datetime import datetime

from app.modules.approvals.enums import InstanceStatus
from app.shared.schemas.base import ResponseSchema


class RecordApproval(ResponseSchema):
    """The record's latest approval."""

    workflow_instance_id: uuid.UUID
    status: InstanceStatus
    current_step_order: int | None
    submitted_at: datetime
    completed_at: datetime | None
