"""How a task runs the async services: in its own event loop, with its own engine (D-087).

Each task run creates an engine and disposes of it at the end, because pooled connections belong to
the event loop that opened them. The module registry is built once per worker process.
"""

import asyncio
from collections.abc import Awaitable, Callable
from functools import cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import create_engine, create_session_factory
from app.main import build_registry
from app.shared.registries import ModuleRegistry

type SessionFactory = async_sessionmaker[AsyncSession]


def worker_settings() -> Settings:
    """The worker's settings. Tests replace this function to point it at the test database."""
    return get_settings()


@cache
def worker_registry() -> ModuleRegistry:
    """Every installed module, for their event types and handlers."""
    return build_registry()


def run_with_database[ResultT](work: Callable[[SessionFactory], Awaitable[ResultT]]) -> ResultT:
    async def main() -> ResultT:
        engine = create_engine(worker_settings(), application_name="ems-erp-worker")
        try:
            return await work(create_session_factory(engine))
        finally:
            await engine.dispose()

    return asyncio.run(main())
