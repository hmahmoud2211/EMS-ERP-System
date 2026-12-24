"""Who sees and changes which purchase requests (D-167, PERMISSIONS §3).

A grant reaches a request through whoever asked for it, the department it is for, or its warehouse.
Its approvers read it while they decide, without any permission of the module. What the caller can't
see is `404`; what they see but may not change is `403`.
"""

import uuid

from sqlalchemy import ColumnElement, false, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.approvals.interface import lock_approval, reviews
from app.modules.inventory.interface import in_warehouses
from app.modules.organizations.interface import Department, departments_in
from app.modules.procurement import permissions
from app.modules.procurement.models import (
    PURCHASE_REQUEST,
    PurchaseRequest,
    PurchaseRequestLine,
)
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.configuration import Configuration, ConfigurationSource
from app.shared.services.coverage import covers
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version


class RequestDesk:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.requests = RecordRepository(session, PurchaseRequest, caller.organization_id)
        self.lines = RecordRepository(session, PurchaseRequestLine, caller.organization_id)

    async def scope(self, permission: str) -> OrgScope | None:
        grant = await self.caller.grant_for(permission)
        return None if grant is None else OrgScope(self.organization_id, grant.scope, grant.reach)

    async def reached(self, permission: str) -> ColumnElement[bool]:
        """Those that the caller's grant of the permission covers."""
        scope = await self.scope(permission)
        if scope is None:
            return false()
        if scope.is_organization_wide:
            return true()
        departments = select(Department.id).where(
            Department.organization_id == self.organization_id, departments_in(scope)
        )
        return or_(
            await covers(self.registry, self.caller, permission, PurchaseRequest.requested_by_id),
            PurchaseRequest.department_id.in_(departments),
            in_warehouses(scope, PurchaseRequest.warehouse_id),
        )

    async def page(self, query: ListQuery) -> Page[PurchaseRequest]:
        statement = self.requests.scoped(await self.reached(permissions.VIEW))
        return await paginate(self.session, statement, query)

    async def seen(self, request_id: uuid.UUID) -> PurchaseRequest | None:
        request = await self.requests.one(
            PurchaseRequest.id == request_id, await self.reached(permissions.VIEW)
        )
        if request is not None or not await reviews(
            self.session, self.organization_id, self.user_id, PURCHASE_REQUEST, request_id
        ):
            return request
        return await self.requests.get(request_id)

    async def may_manage(self, request_id: uuid.UUID) -> bool:
        reached = await self.reached(permissions.REQUESTS_CREATE)
        return await self.requests.any(PurchaseRequest.id == request_id, reached)

    async def to_change(self, request_id: uuid.UUID, version: int | None = None) -> PurchaseRequest:
        """Locked after its approval in progress, the order an approver's decision takes too, and
        still at the version the caller read."""
        if not await self.may_manage(request_id):
            found(await self.seen(request_id))
            raise AppError(ErrorCode.PERMISSION_DENIED)
        await lock_approval(self.session, self.organization_id, PURCHASE_REQUEST, request_id)
        request = found(await self.requests.get(request_id, lock=True))
        if version is not None:
            ensure_version(request.version, version)
        return request

    async def configuration(self) -> Configuration:
        """Which modules the organization has on."""
        source = ConfigurationSource(
            self.registry.feature_flags, self.registry.configuration_reader
        )
        return await source.for_organization(self.session, self.organization_id)

    async def lines_of(self, request_id: uuid.UUID) -> list[PurchaseRequestLine]:
        return list(
            await self.lines.all(
                PurchaseRequestLine.purchase_request_id == request_id,
                order_by=(PurchaseRequestLine.position,),
            )
        )

    async def committed(self, request: PurchaseRequest) -> PurchaseRequest:
        await self.session.commit()
        await self.session.refresh(request)
        return request
