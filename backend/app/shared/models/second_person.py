"""What one person asks for and another decides on, such as a stock adjustment or a supplier's bank
account (PERMISSIONS §8, SoD-08, SoD-09, D-163, D-166).

A model adds `DecidedMixin` and `decision_rules()`, so the database holds the two apart as well as
the service, which decides with `app.shared.services.second_person`.
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.shared.models.base import VersionMixin
from app.shared.models.columns import enum_check

DECISION_NOTE_MAX_LENGTH: Final = 500


class DecisionStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    # By whoever asked, before anybody decided.
    CANCELLED = "cancelled"
    # It was approved, and holds no more.
    CLOSED = "closed"


class DecidedMixin(VersionMixin):
    status: Mapped[str] = mapped_column(String(20), server_default=DecisionStatus.PENDING.value)
    decided_at: Mapped[datetime | None]
    decision_note: Mapped[str | None] = mapped_column(String(DECISION_NOTE_MAX_LENGTH))

    @declared_attr
    def requested_by_id(cls) -> Mapped[uuid.UUID]:  # noqa: N805  # SQLAlchemy passes the class.
        return mapped_column(ForeignKey("users.id"))

    @declared_attr
    def decided_by_id(cls) -> Mapped[uuid.UUID | None]:  # noqa: N805
        return mapped_column(ForeignKey("users.id"))


def decision_rules() -> tuple[CheckConstraint, ...]:
    return (
        enum_check("status", DecisionStatus),
        CheckConstraint("decided_by_id <> requested_by_id", name="decided_by_another"),
        CheckConstraint(
            "(decided_by_id IS NOT NULL) = (status IN ('approved', 'rejected', 'closed'))"
            " AND (decided_by_id IS NULL) = (decided_at IS NULL)",
            name="decided_by_somebody",
        ),
    )
