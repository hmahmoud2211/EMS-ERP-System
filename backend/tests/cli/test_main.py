"""The entry point: usage, exit codes, and refusals that never show the values given (D-075)."""

import pytest
from pydantic import ValidationError

from app.cli import __main__ as cli
from app.cli.inputs import CliError, Inputs
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.users.schemas.users import UserCreate

SECRET = "short-pw"  # A synthetic value that must never be printed.


def test_every_command_is_offered() -> None:
    for command in ("bootstrap-admin", "sync-permissions", "create-bucket", "seed"):
        assert cli.parse([command]) == command


@pytest.mark.parametrize("argv", [[], ["unknown"], ["seed", "--password", SECRET]])
def test_a_usage_error_exits_with_2(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        cli.parse(argv)
    assert raised.value.code == 2
    assert "usage:" in capsys.readouterr().err


def test_a_refusal_shows_codes_and_fields_only() -> None:
    detail = ErrorDetail(field="password", code=FieldErrorCode.TOO_SHORT, message=SECRET)
    refusal = AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    assert cli.explain(refusal) == "Refused: validation_error (password: too_short)"
    assert cli.explain(AppError(ErrorCode.NOT_FOUND)) == "Refused: not_found"
    assert cli.explain(CliError("Set EMS_ADMIN_EMAIL.")) == "Set EMS_ADMIN_EMAIL."


def test_invalid_input_names_the_field_not_the_value() -> None:
    with pytest.raises(ValidationError) as raised:
        UserCreate(email="first.admin@ems-test.example", display_name="Admin", password=SECRET)
    explained = cli.explain(raised.value)
    assert explained == "Invalid input: password: string_too_short"
    assert SECRET not in explained


def _returning(message: str) -> object:
    async def fake(command: str, inputs: Inputs) -> str:
        assert command == "sync-permissions"
        assert isinstance(inputs, Inputs)
        return message

    return fake


def _raising(error: Exception) -> object:
    async def fake(command: str, inputs: Inputs) -> str:
        raise error

    return fake


def test_success_prints_to_stdout_and_exits_0(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "_main", _returning("Permissions are up to date."))
    assert cli.main(["sync-permissions"]) == 0
    output = capsys.readouterr()
    assert output.out == "Permissions are up to date.\n"
    assert output.err == ""


@pytest.mark.parametrize(
    ("error", "shown"),
    [
        (CliError("Run bootstrap-admin first."), "Run bootstrap-admin first."),
        (AppError(ErrorCode.NOT_FOUND), "Refused: not_found"),
    ],
)
def test_a_refusal_prints_to_stderr_and_exits_1(
    error: Exception,
    shown: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli, "_main", _raising(error))
    assert cli.main(["sync-permissions"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == f"{shown}\n"
