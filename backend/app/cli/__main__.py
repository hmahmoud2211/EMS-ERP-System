"""`uv run python -m app.cli <command>` (see `app/cli/__init__.py`).

Exit codes: 0 done (including "nothing to do"), 1 refused or invalid input, 2 a usage error.
"""

import argparse
import asyncio
import os
import sys
from collections.abc import Awaitable, Callable, Sequence
from typing import Final

from pydantic import ValidationError

from app.cli.bootstrap_admin import bootstrap_admin
from app.cli.inputs import CliError, Inputs
from app.cli.permissions import sync
from app.cli.runtime import Runtime, open_runtime
from app.cli.seed import seed
from app.cli.storage import create_bucket
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import setup_logging

type Command = Callable[[Runtime, Inputs], Awaitable[str]]


async def _sync(runtime: Runtime, _: Inputs) -> str:
    return await sync(runtime)


COMMANDS: Final[dict[str, tuple[str, Command]]] = {
    "bootstrap-admin": (
        "Create the first super admin (EMS_ADMIN_EMAIL, EMS_ADMIN_NAME, EMS_ADMIN_PASSWORD) and, "
        "if there is none, the first organization (EMS_ORGANIZATION_*).",
        bootstrap_admin,
    ),
    "sync-permissions": ("Bring the permission catalogue in line with the code.", _sync),
    "create-bucket": ("Create the private bucket that files are kept in.", create_bucket),
    "seed": (
        "Add the synthetic demo organization (EMS_SEED_PASSWORD). Never in production.",
        seed,
    ),
}


def parse(argv: Sequence[str] | None) -> str:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    for name, (summary, _) in COMMANDS.items():
        commands.add_parser(name, help=summary, description=summary)
    command: str = parser.parse_args(argv).command
    return command


def explain(error: Exception) -> str:
    """The operator's view of a refusal: codes and fields, never values."""
    if isinstance(error, AppError):
        fields = "; ".join(f"{detail.field}: {detail.code}" for detail in error.details)
        return f"Refused: {error.code}" + (f" ({fields})" if fields else "")
    if isinstance(error, ValidationError):
        problems = (
            f"{'.'.join(str(part) for part in item['loc'])}: {item['type']}"
            for item in error.errors()
        )
        return "Invalid input: " + "; ".join(problems)
    return str(error)


async def run(command: str, runtime: Runtime, inputs: Inputs) -> str:
    return await COMMANDS[command][1](runtime, inputs)


async def _main(command: str, inputs: Inputs) -> str:
    settings = get_settings()
    # The security events a command records are logged as JSON on stderr, like the API's.
    setup_logging(settings.log_level, sys.stderr)
    async with open_runtime(settings) as runtime:
        return await run(command, runtime, inputs)


def main(argv: Sequence[str] | None = None) -> int:
    command = parse(argv)
    inputs = Inputs(os.environ, interactive=sys.stdin.isatty())
    try:
        message = asyncio.run(_main(command, inputs))
    except (CliError, AppError, ValidationError) as error:
        sys.stderr.write(explain(error) + "\n")
        return 1
    sys.stdout.write(message + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
