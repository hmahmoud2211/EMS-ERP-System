"""What somebody asks for and somebody else decides on (SoD-08, D-163)."""

from datetime import datetime

from app.modules.users.interface import UserSummary
from app.shared.models.second_person import DecisionStatus
from app.shared.schemas.base import ResponseSchema


class RequestRead(ResponseSchema):
    status: DecisionStatus
    requested_by: UserSummary | None
    decided_by: UserSummary | None
    decided_at: datetime | None
    decision_note: str | None
    version: int
    created_at: datetime
