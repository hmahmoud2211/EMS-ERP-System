"""Scheduled jobs that modules register for the worker's beat (ARCHITECTURE §16, D-089).

    registry.add_scheduled_job("approvals", ScheduledJob(
        "approvals.escalate_overdue", timedelta(minutes=15), escalate_overdue
    ))

Beat runs each job on its interval through the one worker task `jobs.run`, so a module never imports
the workers. A job gets a `JobContext`: it opens its own sessions from it and commits its own work.
It must be safe to run twice or side by side, and returns how many records it handled, for the log.
"""

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Final

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

if TYPE_CHECKING:
    from app.core.config import Settings
    from app.shared.registries import ModuleRegistry

JOB_NAME: Final = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")


@dataclass(frozen=True, slots=True)
class JobContext:
    """What a job runs with: its own sessions, the installed modules, and the settings (D-091)."""

    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    settings: Settings


type JobWork = Callable[[JobContext], Awaitable[int]]


@dataclass(frozen=True, slots=True)
class ScheduledJob:
    # `<module>.<job>`: a stable identifier, kept in the beat schedule and in queued messages.
    name: str
    every: timedelta
    run: JobWork

    def __post_init__(self) -> None:
        if not JOB_NAME.fullmatch(self.name):
            msg = f"Job name {self.name!r} must be `<module>.<job>`"
            raise ValueError(msg)
        if self.every < timedelta(minutes=1):
            msg = f"Job {self.name!r} runs more often than once a minute"
            raise ValueError(msg)

    @property
    def module_id(self) -> str:
        return self.name.partition(".")[0]
