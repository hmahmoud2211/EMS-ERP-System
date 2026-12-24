"""The bodies of a decision on what somebody else asked for (D-163, D-166)."""

from typing import Annotated

from pydantic import Field, StringConstraints

from app.shared.models.second_person import DECISION_NOTE_MAX_LENGTH
from app.shared.schemas.base import ActionRequest

type DecisionNote = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=DECISION_NOTE_MAX_LENGTH),
]


class ApproveRequest(ActionRequest):
    note: DecisionNote | None = None


class RejectRequest(ActionRequest):
    note: DecisionNote = Field(description="Why, for whoever asked")
