"""Fixed choices of the communication module (D-111)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class AnnouncementStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    WITHDRAWN = "withdrawn"


ANNOUNCEMENT: Final = StateMachine(
    Transition("publish", {AnnouncementStatus.DRAFT}, AnnouncementStatus.PUBLISHED),
    Transition("withdraw", {AnnouncementStatus.PUBLISHED}, AnnouncementStatus.WITHDRAWN),
)
