"""Stored flag choices and module switches (DATABASE_SCHEMA §7). Repositories never commit."""

import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import FeatureFlag, ModuleSetting


class ConfigurationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def flag_choices(
        self, organization_id: uuid.UUID | None
    ) -> tuple[dict[str, bool], dict[str, bool]]:
        """The deployment's choices, and the organization's (empty for None)."""
        deployment = FeatureFlag.organization_id.is_(None)
        condition: Any = deployment
        if organization_id is not None:
            condition = or_(deployment, FeatureFlag.organization_id == organization_id)
        statement = select(FeatureFlag.organization_id, FeatureFlag.key, FeatureFlag.enabled).where(
            condition
        )
        chosen: tuple[dict[str, bool], dict[str, bool]] = ({}, {})
        for owner, key, enabled in await self.session.execute(statement):
            chosen[owner is not None][key] = enabled
        return chosen

    async def switched_off(self, organization_id: uuid.UUID) -> frozenset[str]:
        statement = select(ModuleSetting.module_id).where(
            ModuleSetting.organization_id == organization_id, ModuleSetting.enabled.is_(False)
        )
        return frozenset((await self.session.execute(statement)).scalars())

    async def flag(self, organization_id: uuid.UUID | None, key: str) -> FeatureFlag | None:
        owner = (
            FeatureFlag.organization_id.is_(None)
            if organization_id is None
            else FeatureFlag.organization_id == organization_id
        )
        statement = select(FeatureFlag).where(owner, FeatureFlag.key == key).with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def switch(self, organization_id: uuid.UUID, module_id: str) -> ModuleSetting | None:
        statement = (
            select(ModuleSetting)
            .where(
                ModuleSetting.organization_id == organization_id,
                ModuleSetting.module_id == module_id,
            )
            .with_for_update()
        )
        return (await self.session.execute(statement)).scalar_one_or_none()
