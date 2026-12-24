"""Purchase requests (D-167, BUSINESS_WORKFLOWS B1): somebody asks for something to be purchased,
for their department or one that their grant reaches, for a warehouse, or for a record of another
module that lets them. What it asks for changes until it goes for approval, or once it came back."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import or_, select

from app.core.exceptions import AppError, ErrorCode
from app.modules.documents.interface import has_documents
from app.modules.inventory.interface import check_items, check_warehouse
from app.modules.organizations.interface import Department, departments_in
from app.modules.procurement import permissions
from app.modules.procurement.enums import REQUEST as MACHINE
from app.modules.procurement.enums import REQUEST_EDITABLE, PurchaseRequestStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import PURCHASE_REQUEST, PurchaseRequest, PurchaseRequestLine
from app.modules.procurement.repositories.orders import is_ordered
from app.modules.procurement.schemas.requests import (
    PurchaseRequestCancel,
    PurchaseRequestCreate,
    PurchaseRequestLineWrite,
    PurchaseRequestUpdate,
)
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.numbers import next_request_number
from app.modules.procurement.services.request_checks import (
    check_named,
    check_one_origin,
    expected_total,
    wanted_items,
)
from app.modules.procurement.services.request_desk import RequestDesk
from app.shared.services.currencies import check_currency
from app.shared.services.records import ReferenceCheck, apply, found
from app.shared.services.scope import OrgScope


class PurchaseRequests:
    def __init__(self, desk: RequestDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: PurchaseRequestCreate) -> PurchaseRequest:
        await self._check_origin(payload)
        await check_currency(self.session, payload.currency_code)
        source = payload.source
        request = PurchaseRequest(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            number=await next_request_number(self.session, self.desk.organization_id),
            requested_by_id=self.desk.user_id,
            source_type=source.type if source else None,
            source_id=source.id if source else None,
            status=PurchaseRequestStatus.DRAFT,
            **payload.model_dump(exclude={"lines", "source"}),
        )
        self.session.add(request)
        await self.session.flush()
        await self._write_lines(request, payload.lines)
        return await self.desk.committed(request)

    async def update(
        self, request_id: uuid.UUID, payload: PurchaseRequestUpdate
    ) -> PurchaseRequest:
        request = await self.desk.to_change(request_id, payload.version)
        if request.status not in REQUEST_EDITABLE:
            raise procurement_error(ProcurementError.REQUEST_LOCKED)
        changes = payload.changes()
        changes.pop("lines", None)
        if changes.get("currency_code", request.currency_code) != request.currency_code:
            await check_currency(self.session, changes["currency_code"])
        apply(request, changes)
        if payload.lines is not None:
            for line in await self.desk.lines_of(request_id):
                await self.session.delete(line)
            await self.session.flush()  # Their positions are free again.
            await self._write_lines(request, payload.lines)
            # A change of its lines alone moves its version on too.
            request.updated_at = datetime.now(UTC)
        return await self.desk.committed(request)

    async def delete(self, request_id: uuid.UUID) -> None:
        """A draft: one that never went for approval, or was withdrawn."""
        request = await self.desk.to_change(request_id)
        if request.status != PurchaseRequestStatus.DRAFT:
            raise procurement_error(ProcurementError.REQUEST_LOCKED)
        organization_id = self.desk.organization_id
        if await has_documents(self.session, organization_id, PURCHASE_REQUEST, request_id):
            raise AppError(ErrorCode.RECORD_IN_USE)
        await self.session.delete(request)
        await self.session.commit()

    async def cancel(
        self, request_id: uuid.UUID, payload: PurchaseRequestCancel
    ) -> PurchaseRequest:
        """An approved one that isn't needed any more, and that no order stands for."""
        request = await self.desk.to_change(request_id, payload.version)
        if await is_ordered(self.session, self.desk.organization_id, request_id=request_id):
            raise procurement_error(ProcurementError.ALREADY_ORDERED)
        request.status = MACHINE.target("cancel", request.status)
        request.cancelled_at = datetime.now(UTC)
        request.cancel_reason = payload.reason
        return await self.desk.committed(request)

    async def _check_origin(self, payload: PurchaseRequestCreate) -> None:
        desk = self.desk
        check_one_origin(payload)
        scope = found(await desk.scope(permissions.REQUESTS_CREATE))
        if payload.department_id is not None:
            await self._check_department(scope, payload.department_id)
        elif payload.warehouse_id is not None:
            await check_warehouse(self.session, scope, "warehouse_id", payload.warehouse_id)
        elif payload.source is not None and not await desk.registry.purchase_sources.allows(
            self.session,
            desk.caller,
            await desk.configuration(),
            payload.source.type,
            payload.source.id,
        ):
            raise invalid("source")

    async def _check_department(self, scope: OrgScope, department_id: uuid.UUID) -> None:
        """Whoever may ask at all may ask for the department they work in."""
        reached = departments_in(scope)
        provider = self.desk.registry.placement_provider
        if provider is not None:
            placement = await provider.placement(
                self.session, scope.organization_id, self.desk.user_id
            )
            if placement is not None:
                reached = or_(reached, Department.id == placement.department_id)
        statement = select(Department).where(
            scope.where(Department.organization_id), Department.id == department_id, reached
        )
        references = ReferenceCheck()
        references.check("department_id", await self.session.scalar(statement))
        references.raise_if_any()

    async def _write_lines(
        self, request: PurchaseRequest, lines: Sequence[PurchaseRequestLineWrite]
    ) -> None:
        check_named(lines)
        unit_ids = await check_items(self.session, request.organization_id, wanted_items(lines))
        self.session.add_all(
            PurchaseRequestLine(
                id=uuid.uuid7(),
                organization_id=request.organization_id,
                purchase_request_id=request.id,
                position=position,
                unit_id=unit_id,
                **line.model_dump(exclude={"unit_id"}),
            )
            for position, (line, unit_id) in enumerate(zip(lines, unit_ids, strict=True), start=1)
        )
        request.estimated_total = expected_total(lines)
