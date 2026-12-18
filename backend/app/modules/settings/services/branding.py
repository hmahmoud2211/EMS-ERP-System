"""The organization's brand colours and logo (DESIGN_SYSTEM §6, D-074, D-127).

Null keeps the app's default colour. The logo is an image the organization's documents show, such
as a quotation's PDF. It belongs to the branding through the file service (D-092), and any member
may download it: it is what the organization shows to others.
"""

import uuid
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext, Member
from app.modules.settings.models import OrganizationBranding
from app.modules.settings.permissions import MODULE_ID
from app.modules.settings.schemas.branding import BrandingRead, BrandingUpdate
from app.shared.models.files import FileStatus, StoredFile
from app.shared.services.files.attachments import files_of
from app.shared.services.files.kinds import IMAGES, FilePurpose
from app.shared.services.files.papers import file_owner, take_files
from app.shared.services.records import organization_wide_scope

LOGO: Final = FilePurpose(f"{MODULE_ID}.logo", IMAGES)
NO_BRANDING: Final = BrandingRead(primary_color=None, secondary_color=None, logo_file_id=None)


async def _record(
    session: AsyncSession, organization_id: uuid.UUID, *, lock: bool = False
) -> OrganizationBranding | None:
    statement = select(OrganizationBranding).where(
        OrganizationBranding.organization_id == organization_id
    )
    if lock:
        statement = statement.with_for_update()
    return (await session.execute(statement)).scalar_one_or_none()


async def _logo(session: AsyncSession, record: OrganizationBranding) -> StoredFile | None:
    return next(iter(await files_of(session, file_owner(record))), None)


async def branding_of(session: AsyncSession, organization_id: uuid.UUID) -> BrandingRead:
    record = await _record(session, organization_id)
    if record is None:
        return NO_BRANDING
    logo = await _logo(session, record)
    return BrandingRead(
        primary_color=record.primary_color,
        secondary_color=record.secondary_color,
        logo_file_id=logo.id if logo is not None else None,
    )


async def logo_of(session: AsyncSession, organization_id: uuid.UUID) -> StoredFile | None:
    """The logo, once it can be read: not while it waits for its malware scan."""
    record = await _record(session, organization_id)
    logo = await _logo(session, record) if record is not None else None
    return logo if logo is not None and logo.status == FileStatus.AVAILABLE else None


async def may_read_logo(session: AsyncSession, member: Member, branding_id: uuid.UUID) -> bool:
    """Any member of the organization; the file service has checked it is theirs."""
    return True


class BrandingService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.organization_id = organization_wide_scope(access).organization_id
        self.user_id = access.principal.user_id

    async def get(self) -> BrandingRead:
        return await branding_of(self.session, self.organization_id)

    async def replace(self, payload: BrandingUpdate) -> BrandingRead:
        record = await self._locked()
        record.primary_color = payload.primary_color
        record.secondary_color = payload.secondary_color
        await self.session.commit()
        return await self.get()

    async def set_logo(self, file_id: uuid.UUID | None) -> BrandingRead:
        """The caller's own upload for `settings.logo` (`422 file_id` otherwise); the logo before
        it is given up. None takes the logo away."""
        record = await self._locked()
        file_ids = [file_id] if file_id is not None else []
        await take_files(
            self.session, record, "file_id", file_ids, purpose=LOGO, uploaded_by=self.user_id
        )
        await self.session.commit()
        return await self.get()

    async def _locked(self) -> OrganizationBranding:
        record = await _record(self.session, self.organization_id, lock=True)
        if record is None:
            record = OrganizationBranding(id=uuid.uuid7(), organization_id=self.organization_id)
            self.session.add(record)
            await self.session.flush()
        return record
