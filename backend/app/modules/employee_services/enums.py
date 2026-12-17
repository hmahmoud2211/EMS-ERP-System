"""Fixed choices of the employee services module (D-111)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class ServiceCategory(StrEnum):
    DOCUMENTS = "documents"
    EQUIPMENT = "equipment"
    IT_SUPPORT = "it_support"
    OTHER = "other"


class OrderStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    DECLINED = "declined"


# Still to be done.
PENDING: Final = (OrderStatus.OPEN, OrderStatus.IN_PROGRESS)

ORDER: Final = StateMachine(
    Transition("start", {OrderStatus.OPEN}, OrderStatus.IN_PROGRESS),
    Transition("complete", PENDING, OrderStatus.DONE),
    Transition("decline", PENDING, OrderStatus.DECLINED),
)
