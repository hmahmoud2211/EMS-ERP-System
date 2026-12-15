"""Process-wide resources, opened in the application lifespan and closed on shutdown."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.database import create_engine, create_session_factory
from app.core.redis import create_redis
from app.integrations.object_storage import ObjectStorage


@dataclass(slots=True, frozen=True)
class AppResources:
    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    redis: Redis
    storage: ObjectStorage

    async def close(self) -> None:
        await self.redis.aclose()
        await self.engine.dispose()


def open_resources(settings: Settings) -> AppResources:
    """Creates the clients. Connections are opened lazily, on first use."""
    engine = create_engine(settings)
    return AppResources(
        settings=settings,
        engine=engine,
        session_factory=create_session_factory(engine),
        redis=create_redis(settings),
        storage=ObjectStorage(settings),
    )


def get_resources(app: FastAPI) -> AppResources:
    resources: AppResources = app.state.resources
    return resources


def _request_resources(request: Request) -> AppResources:
    return get_resources(request.app)


# FastAPI dependency: the settings, clients, and session factory of the running app.
Resources = Annotated[AppResources, Depends(_request_resources)]
