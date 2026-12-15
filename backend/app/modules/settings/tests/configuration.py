"""Helpers for other modules' tests: an organization's flag choices, written directly (D-057).

Write the choice before the first request that reads the organization's configuration: the cache
keeps what it read for a minute.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import FeatureFlag


async def choose_flag(
    session: AsyncSession, organization_id: uuid.UUID | None, key: str, *, enabled: bool
) -> None:
    """The organization's choice, or the deployment's for None."""
    session.add(FeatureFlag(organization_id=organization_id, key=key, enabled=enabled))
    await session.commit()
