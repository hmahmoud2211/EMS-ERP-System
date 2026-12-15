"""The organization's brand colours (DESIGN_SYSTEM §6, D-074). Null keeps the app's default."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.settings.models import OrganizationBranding
from app.modules.settings.schemas.branding import BrandingRead, BrandingUpdate
from app.shared.services.records import organization_wide_scope


async def branding_of(session: AsyncSession, organization_id: uuid.UUID) -> BrandingRead:
    statement = select(OrganizationBranding).where(
        OrganizationBranding.organization_id == organization_id
    )
    record = (await session.execute(statement)).scalar_one_or_none()
    if record is None:
        return BrandingRead(primary_color=None, secondary_color=None)
    return BrandingRead.model_validate(record)


class BrandingService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.organization_id = organization_wide_scope(access).organization_id

    async def get(self) -> BrandingRead:
        return await branding_of(self.session, self.organization_id)

    async def replace(self, payload: BrandingUpdate) -> BrandingRead:
        statement = (
            select(OrganizationBranding)
            .where(OrganizationBranding.organization_id == self.organization_id)
            .with_for_update()
        )
        record = (await self.session.execute(statement)).scalar_one_or_none()
        if record is None:
            record = OrganizationBranding(organization_id=self.organization_id)
            self.session.add(record)
        record.primary_color = payload.primary_color
        record.secondary_color = payload.secondary_color
        await self.session.commit()
        return await self.get()
