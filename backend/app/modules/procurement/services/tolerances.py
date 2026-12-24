"""How far a supplier's invoice may differ and still match (D-171). The organization chooses, and
until then nothing may differ."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.procurement.models import ProcurementSettings
from app.modules.procurement.schemas.invoices import (
    ProcurementSettingsRead,
    ProcurementSettingsUpdate,
)
from app.modules.procurement.services.matching import Tolerances
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import guarded_write
from app.shared.services.records import organization_wide_scope

_CONSTRAINTS: Final = {"uq_procurement_settings_organization_id": "quantity_tolerance_percent"}


async def tolerances_of(session: AsyncSession, organization_id: uuid.UUID) -> Tolerances:
    row = await RecordRepository(session, ProcurementSettings, organization_id).one()
    if row is None:
        return Tolerances()
    return Tolerances(row.quantity_tolerance_percent, row.price_tolerance_percent)


async def read_settings(
    session: AsyncSession, organization_id: uuid.UUID
) -> ProcurementSettingsRead:
    chosen = await tolerances_of(session, organization_id)
    return ProcurementSettingsRead(
        quantity_tolerance_percent=chosen.quantity, price_tolerance_percent=chosen.price
    )


async def replace_settings(
    session: AsyncSession, access: AccessContext, payload: ProcurementSettingsUpdate
) -> ProcurementSettingsRead:
    """For invoices compared from now on."""
    organization_id = organization_wide_scope(access).organization_id
    row = await RecordRepository(session, ProcurementSettings, organization_id).one(lock=True)
    async with guarded_write(session, _CONSTRAINTS):
        if row is None:
            row = ProcurementSettings(id=uuid.uuid7(), organization_id=organization_id)
            session.add(row)
        row.quantity_tolerance_percent = payload.quantity_tolerance_percent
        row.price_tolerance_percent = payload.price_tolerance_percent
    await session.commit()
    return await read_settings(session, organization_id)
