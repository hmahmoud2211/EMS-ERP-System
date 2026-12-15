"""State machines declared in code (D-034): which action moves a record from which status to which.

A module declares one machine per status column, next to its enum, and its service asks the machine
for the target of an action instead of comparing statuses by hand:

    EMPLOYMENT = StateMachine(
        Transition("suspend", {EmployeeStatus.ACTIVE}, EmployeeStatus.SUSPENDED),
        Transition("reinstate", {EmployeeStatus.SUSPENDED}, EmployeeStatus.ACTIVE),
    )
    target = EMPLOYMENT.target("suspend", employee.status)  # 409 invalid_state_transition

The machine knows only the statuses. Business rules that also decide whether an action may run,
such as "no direct reports", stay in the service. A record with only two statuses toggled by a pair
of actions can keep using `records.change_status`.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from app.core.exceptions import AppError, ErrorCode


@dataclass(frozen=True, slots=True, init=False)
class Transition[StatusT: StrEnum]:
    action: str
    sources: frozenset[StatusT]
    target: StatusT

    def __init__(self, action: str, sources: Iterable[StatusT], target: StatusT) -> None:
        object.__setattr__(self, "action", action)
        object.__setattr__(self, "sources", frozenset(sources))
        object.__setattr__(self, "target", target)


class StateMachine[StatusT: StrEnum]:
    def __init__(self, *transitions: Transition[StatusT]) -> None:
        if not transitions:
            msg = "A state machine needs at least one transition"
            raise ValueError(msg)
        by_action: dict[str, Transition[StatusT]] = {}
        for transition in transitions:
            if transition.action in by_action:
                msg = f"Action {transition.action!r} is declared twice"
                raise ValueError(msg)
            if not transition.sources:
                msg = f"Action {transition.action!r} has no source status"
                raise ValueError(msg)
            if transition.target in transition.sources:
                msg = f"Action {transition.action!r} leads from {transition.target!r} to itself"
                raise ValueError(msg)
            by_action[transition.action] = transition
        self._transitions = by_action

    def can(self, action: str, current: str) -> bool:
        """Whether `action` may run on a record whose status is `current`."""
        transition = self._transitions.get(action)
        return transition is not None and current in transition.sources

    def target(self, action: str, current: str) -> StatusT:
        """The status `action` leads to from `current`, or `409 invalid_state_transition`.

        An action the machine does not declare is a programming error, not a client error.
        """
        transition = self._transitions.get(action)
        if transition is None:
            msg = f"Unknown action {action!r}"
            raise KeyError(msg)
        if current not in transition.sources:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return transition.target

    def actions(self, current: str) -> tuple[str, ...]:
        """The actions available from `current`, in declaration order."""
        return tuple(
            action
            for action, transition in self._transitions.items()
            if current in transition.sources
        )
