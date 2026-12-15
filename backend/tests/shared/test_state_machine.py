"""The state-machine helper (D-034) and the employment machine declared with it."""

from enum import StrEnum

import pytest

from app.core.exceptions import AppError, ErrorCode
from app.modules.employees.enums import EmployeeStatus
from app.modules.employees.services.employment import EMPLOYMENT
from app.shared.services.state_machine import StateMachine, Transition


class Door(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    LOCKED = "locked"


DOOR = StateMachine(
    Transition("close", {Door.OPEN}, Door.CLOSED),
    Transition("open", {Door.CLOSED}, Door.OPEN),
    Transition("lock", [Door.OPEN, Door.CLOSED], Door.LOCKED),
)


def test_target_follows_a_declared_transition() -> None:
    assert DOOR.target("close", Door.OPEN) is Door.CLOSED
    assert DOOR.target("lock", Door.OPEN) is Door.LOCKED
    assert DOOR.target("lock", Door.CLOSED) is Door.LOCKED


def test_target_accepts_the_stored_string() -> None:
    assert DOOR.target("open", "closed") is Door.OPEN


@pytest.mark.parametrize(("action", "current"), [("close", Door.CLOSED), ("open", Door.LOCKED)])
def test_target_refuses_a_status_the_action_does_not_leave(action: str, current: Door) -> None:
    with pytest.raises(AppError) as raised:
        DOOR.target(action, current)
    assert raised.value.code == ErrorCode.INVALID_STATE_TRANSITION
    assert raised.value.status_code == 409


def test_target_of_an_undeclared_action_is_a_programming_error() -> None:
    with pytest.raises(KeyError, match="unlock"):
        DOOR.target("unlock", Door.LOCKED)


def test_can_answers_without_raising() -> None:
    assert DOOR.can("open", Door.CLOSED)
    assert not DOOR.can("open", Door.OPEN)
    assert not DOOR.can("unlock", Door.LOCKED)


def test_actions_lists_what_a_status_allows_in_declaration_order() -> None:
    assert DOOR.actions(Door.OPEN) == ("close", "lock")
    assert DOOR.actions(Door.CLOSED) == ("open", "lock")
    assert DOOR.actions(Door.LOCKED) == ()


def test_transition_sources_are_frozen() -> None:
    transition = Transition("lock", [Door.OPEN, Door.OPEN], Door.LOCKED)
    assert transition.sources == frozenset({Door.OPEN})


@pytest.mark.parametrize(
    ("transitions", "message"),
    [
        ((), "at least one transition"),
        (
            (
                Transition("close", {Door.OPEN}, Door.CLOSED),
                Transition("close", {Door.LOCKED}, Door.CLOSED),
            ),
            "declared twice",
        ),
        ((Transition("close", (), Door.CLOSED),), "no source status"),
        ((Transition("close", {Door.CLOSED}, Door.CLOSED),), "to itself"),
    ],
)
def test_a_malformed_machine_is_refused_when_declared(
    transitions: tuple[Transition[Door], ...], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        StateMachine(*transitions)


@pytest.mark.parametrize(
    ("action", "allowed_from"),
    [
        ("suspend", {EmployeeStatus.ACTIVE}),
        ("reinstate", {EmployeeStatus.SUSPENDED, EmployeeStatus.LEFT}),
        ("end-employment", {EmployeeStatus.ACTIVE, EmployeeStatus.SUSPENDED}),
    ],
)
def test_the_employment_machine_keeps_the_phase_1_rules(
    action: str, allowed_from: set[EmployeeStatus]
) -> None:
    assert {status for status in EmployeeStatus if EMPLOYMENT.can(action, status)} == allowed_from
