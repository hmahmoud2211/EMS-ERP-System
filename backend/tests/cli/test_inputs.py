"""Values from the environment, else a prompt; secrets asked twice (D-075)."""

from collections.abc import Iterator

import pytest

from app.cli.inputs import CliError, Inputs


def answers(*values: str) -> Iterator[str]:
    return iter(values)


def test_the_environment_comes_first() -> None:
    inputs = Inputs({"EMS_X": " value "}, interactive=True, ask=lambda _: "prompted")
    assert inputs.required("EMS_X", "X") == "value"
    assert inputs.optional("EMS_X", "X") == "value"


def test_a_terminal_is_asked_for_what_is_missing() -> None:
    replies = answers("typed", "")
    inputs = Inputs({}, interactive=True, ask=lambda _: next(replies))
    assert inputs.required("EMS_X", "X") == "typed"
    assert inputs.optional("EMS_Y", "Y") is None


def test_without_a_terminal_a_missing_value_names_its_variable() -> None:
    inputs = Inputs({}, interactive=False)
    assert inputs.optional("EMS_X", "X") is None
    with pytest.raises(CliError, match="set EMS_X"):
        inputs.required("EMS_X", "X")
    with pytest.raises(CliError, match="set EMS_SECRET"):
        inputs.secret("EMS_SECRET", "Secret")


def test_a_secret_is_asked_twice_and_must_match() -> None:
    same = answers("one-secret", "one-secret")
    assert Inputs({}, True, ask_hidden=lambda _: next(same)).secret("EMS_S", "S") == "one-secret"
    differ = answers("one-secret", "another")
    with pytest.raises(CliError, match="differ"):
        Inputs({}, True, ask_hidden=lambda _: next(differ)).secret("EMS_S", "S")
    empty = answers("", "")
    with pytest.raises(CliError):
        Inputs({}, True, ask_hidden=lambda _: next(empty)).secret("EMS_S", "S")


def test_a_secret_from_the_environment_is_not_asked_for() -> None:
    def refuse(_: str) -> str:
        raise AssertionError

    inputs = Inputs({"EMS_S": "from-env"}, interactive=True, ask_hidden=refuse)
    assert inputs.secret("EMS_S", "S") == "from-env"
