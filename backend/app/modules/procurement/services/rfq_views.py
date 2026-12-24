"""Builds the read models of requests for quotation, with a fixed number of queries per page
(D-168). Nothing here holds a price."""

import uuid
from collections.abc import Collection

from app.modules.inventory.interface import named_products, named_units
from app.modules.procurement import permissions
from app.modules.procurement.enums import RfqStatus, SupplierResponse
from app.modules.procurement.models import Rfq, SupplierContact, SupplierSelection
from app.modules.procurement.repositories.rfqs import counts_of, lines_with_wanted
from app.modules.procurement.schemas.rfqs import (
    RfqContact,
    RfqLineRead,
    RfqListItem,
    RfqRead,
    RfqRequestSummary,
    RfqSupplierRead,
    SelectionRead,
)
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.procurement.services.desk import may
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.modules.users.interface import user_summaries
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import found


async def rfq_items(desk: RfqDesk, rfqs: Collection[Rfq]) -> list[RfqListItem]:
    requests = await desk.requests.requests.among({each.purchase_request_id for each in rfqs})
    asked, quoted = await counts_of(desk.session, desk.organization_id, {each.id for each in rfqs})
    return [
        RfqListItem(
            id=rfq.id,
            number=rfq.number,
            title=rfq.title,
            purchase_request=RfqRequestSummary.model_validate(requests[rfq.purchase_request_id]),
            respond_by=rfq.respond_by,
            status=RfqStatus(rfq.status),
            supplier_count=asked.get(rfq.id, 0),
            quotation_count=quoted.get(rfq.id, 0),
            version=rfq.version,
            created_at=rfq.created_at,
            updated_at=rfq.updated_at,
        )
        for rfq in rfqs
    ]


async def rfq_read(desk: RfqDesk, rfq: Rfq) -> RfqRead:
    """With its lines, the suppliers asked, and what the caller may do with it."""
    [item] = await rfq_items(desk, [rfq])
    selection = await selection_of(desk, rfq.id)
    return RfqRead(
        **dict(item),
        notes=rfq.notes,
        lines=await rfq_lines(desk, rfq.id),
        suppliers=await asked_suppliers(desk, rfq.id),
        sent_at=rfq.sent_at,
        closed_at=rfq.closed_at,
        cancelled_at=rfq.cancelled_at,
        cancel_reason=rfq.cancel_reason,
        selection=await selection_read(desk, selection) if selection else None,
        can_manage=await may(desk.caller, permissions.RFQS_MANAGE),
        can_view_prices=await may(desk.caller, permissions.PRICES_VIEW),
        can_select=await may(desk.caller, permissions.QUOTATIONS_COMPARE),
    )


async def rfq_lines(desk: RfqDesk, rfq_id: uuid.UUID) -> list[RfqLineRead]:
    session, organization_id = desk.session, desk.organization_id
    lines = await lines_with_wanted(session, organization_id, rfq_id)
    products = await named_products(
        session, organization_id, {wanted.product_id for _, wanted in lines if wanted.product_id}
    )
    units = await named_units(session, organization_id, {wanted.unit_id for _, wanted in lines})
    return [
        RfqLineRead(
            id=line_id,
            request_line_id=wanted.id,
            product=products.get(wanted.product_id) if wanted.product_id else None,
            description=wanted.description,
            unit=units[wanted.unit_id],
            quantity=wanted.quantity,
            note=wanted.note,
        )
        for line_id, wanted in lines
    ]


async def asked_suppliers(desk: RfqDesk, rfq_id: uuid.UUID) -> list[RfqSupplierRead]:
    asked = await desk.asked_of(rfq_id)
    quotations = {each.supplier_id: each.id for each in await desk.quotations_of(rfq_id)}
    suppliers = await desk.suppliers.among({each.supplier_id for each in asked})
    contacts = await RecordRepository(desk.session, SupplierContact, desk.organization_id).among(
        {each.contact_id for each in asked if each.contact_id}
    )
    items = []
    for each in asked:
        contact = contacts.get(each.contact_id) if each.contact_id else None
        response = SupplierResponse.WAITING
        if each.supplier_id in quotations:
            response = SupplierResponse.QUOTED
        elif each.declined_at is not None:
            response = SupplierResponse.DECLINED
        items.append(
            RfqSupplierRead(
                id=each.id,
                supplier=SupplierSummary.model_validate(suppliers[each.supplier_id]),
                contact=RfqContact.model_validate(contact) if contact else None,
                response=response,
                quotation_id=quotations.get(each.supplier_id),
                declined_at=each.declined_at,
                decline_note=each.decline_note,
            )
        )
    return items


async def selection_of(desk: RfqDesk, rfq_id: uuid.UUID) -> SupplierSelection | None:
    return await desk.selections.one(SupplierSelection.rfq_id == rfq_id)


async def selection_read(desk: RfqDesk, selection: SupplierSelection) -> SelectionRead:
    quotation = found(await desk.quotations.get(selection.quotation_id))
    supplier = found(await desk.suppliers.get(quotation.supplier_id))
    people = await user_summaries(desk.session, {selection.selected_by_id})
    return SelectionRead(
        quotation_id=selection.quotation_id,
        supplier=SupplierSummary.model_validate(supplier),
        selected_by=people.get(selection.selected_by_id),
        selected_at=selection.selected_at,
    )
