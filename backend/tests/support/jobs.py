"""Running the worker's parts, which open their own sessions, inside a test's transaction."""

from collections import Counter

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, async_sessionmaker

from app.shared.registries import ModuleRegistry
from app.shared.services.live import LiveMessage, LivePublisher
from app.shared.services.outbox_dispatcher import OutboxDispatcher, Outcome


def job_sessions(session: AsyncSession) -> async_sessionmaker[AsyncSession]:
    """Sessions for a job, which opens its own: here they share the test's connection, so their
    commits release savepoints and everything still rolls back."""
    connection = session.bind
    assert isinstance(connection, AsyncConnection)
    return async_sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
        autoflush=False,
    )


class Published:
    """Keeps the live messages instead of publishing them."""

    def __init__(self) -> None:
        self.messages: list[LiveMessage] = []

    async def publish(self, messages: list[LiveMessage]) -> None:
        self.messages += messages


async def dispatch(
    session: AsyncSession, registry: ModuleRegistry, publisher: LivePublisher | None = None
) -> Counter[Outcome]:
    """Dispatches every event the test emitted, as the worker would."""
    await session.commit()
    dispatcher = OutboxDispatcher(
        job_sessions(session), registry.events, max_attempts=3, publisher=publisher
    )
    return await dispatcher.dispatch_due(limit=100)
