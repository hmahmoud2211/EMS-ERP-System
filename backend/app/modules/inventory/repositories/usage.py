"""Usage checks that `inventory` registers for the organization structure (ARCHITECTURE §6.3): an
organization or a branch stays active while a warehouse of it is in use."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import Warehouse
from app.modules.organizations.interface import RecordStatus, usage
from app.shared.repositories.records import RecordRepository
from app.shared.services.usage import UsageCheck


def _warehouses_of(column: Any) -> UsageCheck:
    async def check(
        session: AsyncSession, organization_id: uuid.UUID, record_id: uuid.UUID
    ) -> bool:
        warehouses = RecordRepository(session, Warehouse, organization_id)
        return await warehouses.any(column == record_id, Warehouse.status == RecordStatus.ACTIVE)

    return check


USAGE_CHECKS: dict[str, UsageCheck] = {
    usage.ORGANIZATION: _warehouses_of(Warehouse.organization_id),
    usage.BRANCH: _warehouses_of(Warehouse.branch_id),
}
