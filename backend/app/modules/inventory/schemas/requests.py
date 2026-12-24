"""What somebody asks for and somebody else decides on (SoD-08, D-163)."""

from datetime import datetime

from pydantic import Field

from app.modules.inventory.enums import StockRequestStatus
from app.modules.inventory.schemas.operations import OperationNote
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import ActionRequest, ResponseSchema


class ApproveRequest(ActionRequest):
    note: OperationNote | None = None


class RejectRequest(ActionRequest):
    note: OperationNote = Field(description="Why, for whoever asked")


class RequestRead(ResponseSchema):
    status: StockRequestStatus
    requested_by: UserSummary | None
    decided_by: UserSummary | None
    decided_at: datetime | None
    decision_note: str | None
    version: int
    created_at: datetime
