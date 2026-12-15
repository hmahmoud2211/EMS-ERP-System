"""Values the operator gives a command: from the environment, else a prompt (D-075).

Secrets are read from the environment or a hidden prompt, never from arguments, so they stay out of
the shell history and the process list. Nothing here prints them.
"""

import getpass
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field


class CliError(Exception):
    """A problem the operator must fix. Printed without a traceback."""


def _hidden(label: str) -> str:
    return getpass.getpass(label)


@dataclass
class Inputs:
    environ: Mapping[str, str]
    interactive: bool
    ask: Callable[[str], str] = field(default=input)
    ask_hidden: Callable[[str], str] = field(default=_hidden)

    def optional(self, name: str, label: str) -> str | None:
        value = self.environ.get(name, "").strip()
        if not value and self.interactive:
            value = self.ask(f"{label} (optional): ").strip()
        return value or None

    def required(self, name: str, label: str) -> str:
        value = self.environ.get(name, "").strip()
        if not value and self.interactive:
            value = self.ask(f"{label}: ").strip()
        if not value:
            msg = f"{label} is required: set {name}, or run the command in a terminal."
            raise CliError(msg)
        return value

    def secret(self, name: str, label: str) -> str:
        """Asked twice when prompted, so a typo can't lock the operator out."""
        value = self.environ.get(name, "")
        if value:
            return value
        if not self.interactive:
            msg = f"{label} is required: set {name}, or run the command in a terminal."
            raise CliError(msg)
        first = self.ask_hidden(f"{label}: ")
        if not first or first != self.ask_hidden(f"{label} again: "):
            msg = "The two entries are empty or differ."
            raise CliError(msg)
        return first
