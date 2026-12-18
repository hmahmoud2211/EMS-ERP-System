"""Who sees and changes which quotations (D-126, PERMISSIONS §3).

A quotation is its owner's. A caller sees one when their `sales.view` covers the owner, and
changes it when the permission for that covers them too. Its approvers read it while they decide,
without any permission of the module. Costs and margins show when `sales.quotations.cost_view`
covers the owner. What the caller can't see is `404`; what they see but may not change is `403`.
"""

import uuid

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.approvals.interface import lock_approval, reviews
from app.modules.sales import permissions
from app.modules.sales.models import QUOTATION, Quotation
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.coverage import covers
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class SalesDesk:
    """The caller's quotations, for the module's services."""

    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.quotations = RecordRepository(session, Quotation, self.organization_id)

    async def owned(self, permission: str) -> ColumnElement[bool]:
        """Those whose owner the caller's grant of the permission covers."""
        return await covers(self.registry, self.caller, permission, Quotation.owner_user_id)

    async def page(self, query: ListQuery) -> Page[Quotation]:
        statement = self.quotations.scoped(await self.owned(permissions.VIEW))
        return await paginate(self.session, statement, query)

    async def seen(self, quotation_id: uuid.UUID) -> Quotation | None:
        quotation = await self.quotations.one(
            Quotation.id == quotation_id, await self.owned(permissions.VIEW)
        )
        if quotation is not None or not await self.reviews(quotation_id):
            return quotation
        return await self.quotations.get(quotation_id)

    async def reviews(self, quotation_id: uuid.UUID) -> bool:
        """Whether the caller is one of its approvers now."""
        return await reviews(
            self.session, self.organization_id, self.user_id, QUOTATION, quotation_id
        )

    async def to_read(self, quotation_id: uuid.UUID) -> Quotation:
        return found(await self.seen(quotation_id))

    async def may(self, permission: str, quotation_id: uuid.UUID) -> bool:
        return await self.quotations.any(Quotation.id == quotation_id, await self.owned(permission))

    async def to_change(
        self, quotation_id: uuid.UUID, permission: str, version: int | None = None
    ) -> Quotation:
        """Locked after its approval in progress, the order an approver's decision takes too, and
        still at the version the caller read."""
        await self.to_read(quotation_id)
        await lock_approval(self.session, self.organization_id, QUOTATION, quotation_id)
        quotation = found(await self.quotations.get(quotation_id, lock=True))
        if not await self.may(permission, quotation_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(quotation.version, version)
        return quotation
