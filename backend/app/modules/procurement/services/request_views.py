"""Builds the read models of purchase requests, with a fixed number of queries per page (D-167)."""

from collections.abc import Collection

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.inventory.interface import named_products, named_units, named_warehouses
from app.modules.organizations.interface import Department, DepartmentSummary, find_all
from app.modules.procurement.enums import BudgetCheck, PurchaseRequestStatus
from app.modules.procurement.models import PURCHASE_REQUEST, PurchaseRequest
from app.modules.procurement.schemas.requests import (
    PurchaseRequestLineRead,
    PurchaseRequestListItem,
    PurchaseRequestRead,
)
from app.modules.procurement.services.request_approval import origin_of
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.users.interface import user_summaries
from app.shared.schemas.money import money
from app.shared.schemas.sources import SourceRead


async def request_items(
    desk: RequestDesk, requests: Collection[PurchaseRequest]
) -> list[PurchaseRequestListItem]:
    session, organization_id = desk.session, desk.organization_id
    departments = await find_all(
        session, organization_id, Department, {r.department_id for r in requests if r.department_id}
    )
    warehouses = await named_warehouses(
        session, organization_id, {r.warehouse_id for r in requests if r.warehouse_id}
    )
    people = await user_summaries(session, {request.requested_by_id for request in requests})
    items = []
    for request in requests:
        department = departments.get(request.department_id) if request.department_id else None
        source = None
        if request.source_type is not None and request.source_id is not None:
            source = SourceRead(type=request.source_type, id=request.source_id)
        items.append(
            PurchaseRequestListItem(
                id=request.id,
                number=request.number,
                title=request.title,
                origin=origin_of(request),
                department=DepartmentSummary.model_validate(department) if department else None,
                warehouse=warehouses.get(request.warehouse_id) if request.warehouse_id else None,
                source=source,
                requested_by=people.get(request.requested_by_id),
                needed_by=request.needed_by,
                estimated_total=money(request.estimated_total, request.currency_code),
                status=PurchaseRequestStatus(request.status),
                budget_check=BudgetCheck(request.budget_check) if request.budget_check else None,
                version=request.version,
                created_at=request.created_at,
                updated_at=request.updated_at,
            )
        )
    return items


async def request_read(desk: RequestDesk, request: PurchaseRequest) -> PurchaseRequestRead:
    """With its lines, its approval, and what the caller may do with it."""
    [item] = await request_items(desk, [request])
    state = await current_approval(desk.session, desk.organization_id, PURCHASE_REQUEST, request.id)
    return PurchaseRequestRead(
        **dict(item),
        reason=request.reason,
        currency_code=request.currency_code,
        lines=await _lines(desk, request),
        submitted_at=request.submitted_at,
        approved_at=request.approved_at,
        cancelled_at=request.cancelled_at,
        cancel_reason=request.cancel_reason,
        approval=RecordApproval.model_validate(state) if state is not None else None,
        can_manage=await desk.may_manage(request.id),
    )


async def _lines(desk: RequestDesk, request: PurchaseRequest) -> list[PurchaseRequestLineRead]:
    lines = await desk.lines_of(request.id)
    products = await named_products(
        desk.session, desk.organization_id, {each.product_id for each in lines if each.product_id}
    )
    units = await named_units(desk.session, desk.organization_id, {each.unit_id for each in lines})
    return [
        PurchaseRequestLineRead(
            id=line.id,
            product=products.get(line.product_id) if line.product_id else None,
            description=line.description,
            unit=units[line.unit_id],
            quantity=line.quantity,
            estimated_unit_price=line.estimated_unit_price,
            note=line.note,
        )
        for line in lines
    ]
